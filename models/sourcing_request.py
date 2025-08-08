# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class SourcingLineImage(models.Model):
    _name = 'tradesuite.sourcing.line.image'
    _description = 'Sourcing Line Image'
    _order = 'sequence, id'

    name = fields.Char(string='Name', compute='_compute_name', store=True)
    sequence = fields.Integer(string='Sequence', default=10)
    sourcing_line_id = fields.Many2one('tradesuite.sourcing.line', string='Sourcing Line', required=True, ondelete='cascade')
    image = fields.Binary(string='Image', attachment=True, required=True)
    filename = fields.Char(string='Filename')
    description = fields.Char(string='Description')

    @api.depends('filename', 'description')
    def _compute_name(self):
        for record in self:
            if record.filename:
                record.name = record.filename
            elif record.description:
                record.name = record.description
            else:
                record.name = f'Image {record.id or "New"}'

class SourcingLine(models.Model):
    _name = 'tradesuite.sourcing.line'
    _description = 'Sourcing Request Line'
    _order = 'sequence, id'

    sequence = fields.Integer(string='Sequence', default=10)
    sourcing_request_id = fields.Many2one('tradesuite.sourcing.request', string='Sourcing Request', required=True, ondelete='cascade')
    product_name = fields.Char(string='Product Name', required=True)
    product_specifications = fields.Text(string='Product Specifications', required=True)
    quantity = fields.Float(string='Quantity', required=True, default=1.0)
    unit_of_measure = fields.Many2one('uom.uom', string='Unit of Measure', required=True)
    target_price = fields.Monetary(string='Target Price', currency_field='currency_id')
    currency_id = fields.Many2one('res.currency', string='Currency', 
                                 default=lambda self: self.env.company.currency_id)
    
    # Multiple images
    image_ids = fields.One2many('tradesuite.sourcing.line.image', 'sourcing_line_id', string='Product Images')
    has_images = fields.Boolean(string='Has Images', compute='_compute_has_images', store=True)
    
    # Link to sale order line if created
    sale_order_line_id = fields.Many2one('sale.order.line', string='Sale Order Line', readonly=True)

    @api.depends('image_ids')
    def _compute_has_images(self):
        for record in self:
            record.has_images = bool(record.image_ids)

    def action_view_sourcing_request(self):
        """View the parent sourcing request"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'tradesuite.sourcing.request',
            'res_id': self.sourcing_request_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

class SourcingRequest(models.Model):
    _name = 'tradesuite.sourcing.request'
    _description = 'Sourcing Request'
    _order = 'create_date desc'

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True, 
                      default=lambda self: _('New'))
    
    # Contact Information
    contact_name = fields.Char(string='Contact Person Name', required=True)
    contact_email = fields.Char(string='Contact Email', required=True)
    contact_phone = fields.Char(string='Contact Phone')
    
    # Company Information
    partner_id = fields.Many2one('res.partner', string='Client', required=True)
    currency_id = fields.Many2one('res.currency', string='Currency', 
                                 default=lambda self: self.env.company.currency_id)
    delivery_date = fields.Date(string='Required Delivery Date')
    notes = fields.Text(string='Additional Notes')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('quoted', 'Quotation Created'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', tracking=True)
    
    # Sourcing lines (one-to-many)
    sourcing_line_ids = fields.One2many('tradesuite.sourcing.line', 'sourcing_request_id', string='Sourcing Lines')
    
    # Computed fields
    product_count = fields.Integer(string='Number of Products', compute='_compute_product_count', store=True)
    has_images = fields.Boolean(string='Has Images', compute='_compute_has_images', store=True)
    
    sale_order_id = fields.Many2one('sale.order', string='Created Quotation', readonly=True)
    user_id = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user)
    company_id = fields.Many2one('res.company', string='Company', 
                                default=lambda self: self.env.company)

    @api.depends('sourcing_line_ids')
    def _compute_product_count(self):
        for record in self:
            record.product_count = len(record.sourcing_line_ids)

    @api.depends('sourcing_line_ids.has_images')
    def _compute_has_images(self):
        for record in self:
            record.has_images = any(line.has_images for line in record.sourcing_line_ids)

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('tradesuite.sourcing.request') or _('New')
        return super(SourcingRequest, self).create(vals)

    def action_submit(self):
        """Submit the sourcing request and create draft quotation"""
        self.ensure_one()
        if self.state != 'draft':
            raise ValidationError(_('Only draft requests can be submitted.'))
        
        # Create draft sale order
        sale_order_vals = {
            'partner_id': self.partner_id.id,
            'date_order': fields.Datetime.now(),
            'state': 'draft',
            'user_id': self.env.user.id,
            'company_id': self.env.company.id,
        }
        
        sale_order = self.env['sale.order'].create(sale_order_vals)
        
        # Create sale order lines for each sourcing line
        for line in self.sourcing_line_ids:
            order_line_vals = {
                'order_id': sale_order.id,
                'name': f"{line.product_name}\n\nProduct Specifications:\n{line.product_specifications}",
                'product_uom_qty': line.quantity,
                'product_uom': line.unit_of_measure.id,
                'price_unit': line.target_price,
            }
            
            sale_order_line = self.env['sale.order.line'].create(order_line_vals)
            line.write({'sale_order_line_id': sale_order_line.id})
        
        self.write({
            'state': 'quoted',
            'sale_order_id': sale_order.id,
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': sale_order.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_reset_to_draft(self):
        """Reset sourcing request to draft"""
        self.ensure_one()
        if self.state in ('submitted', 'quoted'):
            self.write({'state': 'draft'})

    def action_cancel(self):
        """Cancel sourcing request"""
        self.ensure_one()
        if self.state != 'cancelled':
            self.write({'state': 'cancelled'})

    def action_view_quotation(self):
        """View the created quotation"""
        self.ensure_one()
        if self.sale_order_id:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'sale.order',
                'res_id': self.sale_order_id.id,
                'view_mode': 'form',
                'target': 'current',
            } 