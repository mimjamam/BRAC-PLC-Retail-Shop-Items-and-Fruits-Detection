# -*- coding: utf-8 -*-
{
    'name': 'PoS IoT',
    'summary': """Fruit detection and weight machine integration.""",
    'description': """
PoS IoT
========
Fruit detection and weight machine integration.
    """,
    'version': '18.0.1.0',
    'author': 'Sysnova Information Systems Limited',
    'website': 'http://sysnova.com',
    'category': 'Tools',
    'sequence': 1,
    'depends': [
        'base',
        'web',
        'mail',
        'portal',
        'point_of_sale',
        'web_responsive',
    ],
    'data': [
        ## Default Data
        "data/ir_sequence.xml",

        ## Security
        "security/ir.model.access.csv",
        
        ## View
        "views/sisl_pos_station_view.xml",
        "views/pos_config_view.xml",
        "views/menus.xml",
    ],
    'qweb': [
        ## Template
        'static/src/xml/*.xml',
    ],
    "assets": {
        'point_of_sale._assets_pos': [
            '/sisl_pos_iot/static/src/**/*',
        ]
    },
    'demo': [
        "demo/sisl_pos_station.xml",
    ],
    'icon': '/sisl_pos_iot/static/description/icon.png',
    'images': [
        'static/description/banner.png',
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
    'price': 0,
    'currency': 'EUR',
    'license': 'OPL-1',
    'contributors': [
        'Jeshad Khan <https://github.com/jeshadkhan>',
        'S.M. Mursalin <https://github.com/SMMursalin>',
    ],
}
