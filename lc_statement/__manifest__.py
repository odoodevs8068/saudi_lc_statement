
{
    'name': "Saudi LC Statement",
    'version': '1.2',
    'summary': 'Lc Statement',
    'sequence': 10,
    'author': "JD DEVS",
    'category': 'Inventory/Purchase',
    'depends': ['base', 'purchase', 'mail', 'web', 'account'],
    'data' : [
        'data/lc_terms.xml',
        'security/groups.xml',
        'security/ir.model.access.csv',
        'views/lc_statement.xml',
    ],
    'assets': {
        'web.assets_backend': [
            "lc_statement/static/src/components/field_widget_component.js",

            "lc_statement/static/src/scss/sty.scss",

            "lc_statement/static/src/views/lc_listview.js",
            "lc_statement/static/src/views/lc_listview.xml",
            "lc_statement/static/src/views/lc_dashboard.js",
            "lc_statement/static/src/views/lc_dashboard.xml",

            "lc_statement/static/src/widget/sty.css",
            "lc_statement/static/src/widget/lc_total_json_widget.js",
            "lc_statement/static/src/widget/lc_total_json_widget.xml",

        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
    'images': ['static/description/assets/screenshots/banner.png'],
    'icon': "/lc_statement/static/description/icon.png",
    'license': 'AGPL-3',
}

