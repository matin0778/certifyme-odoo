from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    certifyme_server = fields.Selection(
        [
            ("apac", "APAC"),
            ("eu2", "EU2"),
            ("us1", "US1"),
            ("butterfly", "Butterfly"),
        ],
        string="CertifyMe Server",
        config_parameter="certifyme_elearning.server",
        default="apac",
    )
    certifyme_api_token = fields.Char(
        string="CertifyMe API Token",
        config_parameter="certifyme_elearning.api_token",
    )
    certifyme_template_id = fields.Char(
        string="CertifyMe Template ID",
        config_parameter="certifyme_elearning.template_id",
    )
    certifyme_auto_issue = fields.Boolean(
        string="Automatically issue on course completion",
        config_parameter="certifyme_elearning.auto_issue",
        default=True,
    )
