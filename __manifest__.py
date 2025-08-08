# -*- coding: utf-8 -*-
{
    'name': 'TradeSuite',
    'version': '1.0.0',
    'category': 'Sales',
    'summary': 'Comprehensive Import/Export Trade Management Suite',
    'description': """
        TradeSuite - Import/Export Management
        =====================================
        A comprehensive trade management solution designed specifically for import and export companies.
    """,
    'author': 'SpectrumCodes',
    'website': 'https://www.spectrumcodes.com',
    'depends': ['base', 'sale', 'website'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/sourcing_request_views.xml',
        'views/menu_views.xml',
        'views/templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'tradesuite/static/src/css/sourcing_form.css',
            'tradesuite/static/src/js/sourcing_form.js',
        ],
    },
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
} 