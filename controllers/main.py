# -*- coding: utf-8 -*-
from odoo import http, fields
from odoo.http import request
import json
import base64


class TradeSuiteController(http.Controller):

    @http.route('/tradesuite/sourcing-form', type='http', auth='public', website=True)
    def sourcing_form(self, **kwargs):
        """Public sourcing form page"""
        return request.render('tradesuite.sourcing_form_template', {
            'countries': request.env['res.country'].sudo().search([]),
            'currencies': request.env['res.currency'].sudo().search([]),
            'uoms': request.env['uom.uom'].sudo().search([]),
        })

    @http.route('/tradesuite/submit-sourcing', type='http', auth='public', methods=['POST'], website=True)
    def submit_sourcing_request(self, **kwargs):
        """Handle sourcing form submission with multiple products"""
        try:
            # Get form data
            contact_name = kwargs.get('contact_name')
            contact_email = kwargs.get('contact_email')
            contact_phone = kwargs.get('contact_phone')
            partner_name = kwargs.get('partner_name')
            partner_phone = kwargs.get('partner_phone')
            currency_id = int(kwargs.get('currency_id', 1))
            delivery_date = kwargs.get('delivery_date') or False
            notes = kwargs.get('notes', '')

            # Get product arrays - handle multiple form fields properly
            product_names = []
            product_specifications = []
            quantities = []
            uom_ids = []
            target_prices = []
            
            # Extract all product data from kwargs
            for key, value in kwargs.items():
                if key.startswith('product_names[') and key.endswith(']'):
                    product_names.append(value)
                elif key.startswith('product_specifications[') and key.endswith(']'):
                    product_specifications.append(value)
                elif key.startswith('quantities[') and key.endswith(']'):
                    quantities.append(value)
                elif key.startswith('uom_ids[') and key.endswith(']'):
                    uom_ids.append(value)
                elif key.startswith('target_prices[') and key.endswith(']'):
                    target_prices.append(value)

            # Debug logging
            print("DEBUG: Form data received:")
            print(f"Contact: {contact_name} - {contact_email}")
            print(f"Company: {partner_name}")
            print(f"Product names: {product_names}")
            print(f"Product specs: {product_specifications}")
            print(f"Quantities: {quantities}")
            print(f"UOM IDs: {uom_ids}")
            print(f"Target prices: {target_prices}")
            print(f"All kwargs keys: {list(kwargs.keys())}")

            # Create or find partner
            partner = request.env['res.partner'].sudo().search([
                ('name', '=', partner_name)
            ], limit=1)
            
            if not partner:
                partner = request.env['res.partner'].sudo().create({
                    'name': partner_name,
                    'phone': partner_phone,
                })

            # Create one sourcing request
            sourcing_request_vals = {
                'contact_name': contact_name,
                'contact_email': contact_email,
                'contact_phone': contact_phone,
                'partner_id': partner.id,
                'currency_id': currency_id,
                'delivery_date': delivery_date,
                'notes': notes,
                'state': 'quoted',
            }
            
            sourcing_request = request.env['tradesuite.sourcing.request'].sudo().create(sourcing_request_vals)

            # Create sourcing lines for each product
            sourcing_lines = []
            if product_names and any(product_names):
                for i in range(len(product_names)):
                    if product_names[i] and product_specifications[i]:
                        # Create sourcing line
                        sourcing_line_vals = {
                            'sourcing_request_id': sourcing_request.id,
                            'product_name': product_names[i],
                            'product_specifications': product_specifications[i],
                            'quantity': float(quantities[i] or 1),
                            'unit_of_measure': int(uom_ids[i] or 1),
                            'target_price': float(target_prices[i] or 0),
                            'currency_id': currency_id,
                        }
                        
                        sourcing_line = request.env['tradesuite.sourcing.line'].sudo().create(sourcing_line_vals)
                        
                        # Handle multiple images for this product line
                        image_data = kwargs.get('image_data')
                        if image_data:
                            try:
                                image_data = json.loads(image_data)
                                # Find images for this row
                                for img_row in image_data:
                                    if img_row.get('rowIndex') == i and img_row.get('images'):
                                        # Create image records for each image
                                        for img_index, image_info in enumerate(img_row['images']):
                                            if image_info.get('fileData'):
                                                # Remove data URL prefix
                                                file_data = image_info['fileData']
                                                if file_data.startswith('data:'):
                                                    file_data = file_data.split(',')[1]
                                                
                                                image_vals = {
                                                    'sourcing_line_id': sourcing_line.id,
                                                    'image': file_data,
                                                    'filename': image_info.get('fileName', f'image_{img_index}.jpg'),
                                                    'description': f'Product image {img_index + 1}',
                                                    'sequence': (img_index + 1) * 10,
                                                }
                                                
                                                request.env['tradesuite.sourcing.line.image'].sudo().create(image_vals)
                            except (json.JSONDecodeError, KeyError, IndexError) as e:
                                print(f"Error processing image data: {e}")
                        
                        sourcing_lines.append(sourcing_line)

            # Create draft sale order
            sale_order_vals = {
                'partner_id': partner.id,
                'date_order': fields.Datetime.now(),
                'state': 'draft',
                'user_id': request.env.user.id,
                'company_id': request.env.company.id,
            }
            
            sale_order = request.env['sale.order'].sudo().create(sale_order_vals)

            # Create sale order lines for each sourcing line
            for sourcing_line in sourcing_lines:
                order_line_vals = {
                    'order_id': sale_order.id,
                    'name': f"{sourcing_line.product_name}\n\nProduct Specifications:\n{sourcing_line.product_specifications}",
                    'product_uom_qty': sourcing_line.quantity,
                    'product_uom': sourcing_line.unit_of_measure.id,
                    'price_unit': sourcing_line.target_price,
                }
                
                sale_order_line = request.env['sale.order.line'].sudo().create(order_line_vals)
                sourcing_line.write({'sale_order_line_id': sale_order_line.id})

            # Link the sale order to the sourcing request
            sourcing_request.write({'sale_order_id': sale_order.id})

            return request.render('tradesuite.sourcing_success_template', {
                'sourcing_request': sourcing_request,
                'sale_order': sale_order,
            })

        except Exception as e:
            return request.render('tradesuite.sourcing_error_template', {
                'error_message': str(e)
            })

    @http.route('/tradesuite/sourcing-success', type='http', auth='public', website=True)
    def sourcing_success(self, **kwargs):
        """Success page after form submission"""
        return request.render('tradesuite.sourcing_success_template', {})

    @http.route('/tradesuite/sourcing-error', type='http', auth='public', website=True)
    def sourcing_error(self, **kwargs):
        """Error page after form submission"""
        return request.render('tradesuite.sourcing_error_template', {}) 