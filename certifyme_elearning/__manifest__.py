{
    "name": "CertifyMe eLearning",
    "version": "18.0.1.0.0",
    "category": "Website/eLearning",
    "summary": "Issue CertifyMe credentials when learners complete an eLearning course",
    "description": """
CertifyMe eLearning
===================
Automatically issues a CertifyMe digital credential when a learner
completes a course in Odoo's eLearning (website_slides) app, plus a
manual issuance action for course managers.

Configuration lives under Settings > CertifyMe.
""",
    "author": "CertifyMe",
    "website": "https://www.certifyme.online/",
    "license": "LGPL-3",
    "images": ["static/description/banner.png"],
    "depends": ["website_slides", "base_setup"],
    "data": [
        "security/ir.model.access.csv",
        "views/certifyme_certificate_views.xml",
        "views/slide_channel_partner_views.xml",
        "views/res_config_settings_views.xml",
        "data/ir_cron_data.xml",
    ],
    "installable": True,
    "application": False,
}
