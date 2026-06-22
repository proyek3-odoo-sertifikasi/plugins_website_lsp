{
    'name': 'Website & Portal LSP',
    'version': '1.0.0',
    'summary': 'Website portal and registration page for LSP',
    'description': 'Modul untuk halaman website portal dan formulir registrasi siswa LSP',
    'category': 'Website',
    'author': 'You',
    'website': '',
    'license': 'LGPL-3',
    'depends': ['base', 'website', 'portal', 'plugins_registrasi', 'plugins_sertifikasi'],
    'data': [
        'data/ir_config_parameter_data.xml',
        'data/res_company_data.xml',
        'views/auth_templates.xml',
        'views/signup_template.xml',
        'views/student_document_template.xml',
        'views/portal_templates.xml',
        'views/website_menu.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'plugins_website_lsp/static/src/css/web_lsp_custom.css',
        ],
    },
    'installable': True,
    'application': True,
    'auto_install': False,
}
