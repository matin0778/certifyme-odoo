import logging

from odoo import api, fields, models

from .certifyme_client import CertifyMeAPIError, CertifyMeClient

_logger = logging.getLogger(__name__)


class CertifyMeCertificate(models.Model):
    _name = "certifyme.certificate"
    _description = "CertifyMe Certificate"
    _order = "id desc"

    partner_id = fields.Many2one("res.partner", string="Recipient", required=True)
    channel_id = fields.Many2one("slide.channel", string="Course", required=True)
    slide_channel_partner_id = fields.Many2one("slide.channel.partner", string="Enrollment")
    status = fields.Selection(
        [("pending", "Pending"), ("issued", "Issued"), ("failed", "Failed")],
        default="pending",
        required=True,
    )
    certificate_id = fields.Char(string="CertifyMe Credential UID")
    verification_url = fields.Char(string="Verification URL")
    failure_reason = fields.Text()

    _sql_constraints = [
        (
            "uniq_partner_channel",
            "unique(partner_id, channel_id)",
            "A certificate has already been requested for this learner and course.",
        )
    ]

    def _get_config(self):
        get_param = self.env["ir.config_parameter"].sudo().get_param
        return {
            "server": get_param("certifyme_elearning.server", "apac"),
            "api_token": get_param("certifyme_elearning.api_token", ""),
            "template_id": get_param("certifyme_elearning.template_id", ""),
        }

    def action_process(self):
        """
        Calls CertifyMe for every 'pending' record in this recordset and
        unconditionally records the outcome. Safe to call repeatedly —
        already-issued/failed records are left untouched by callers that
        filter on status='pending' first (see the cron job).
        """
        config = self._get_config()
        for cert in self:
            try:
                client = CertifyMeClient(server=config["server"], api_token=config["api_token"])
                result = client.issue_credential(
                    name=cert.partner_id.name,
                    email=cert.partner_id.email or "",
                    template_id=config["template_id"],
                    text=cert.channel_id.name or "",
                )
                cert.write(
                    {
                        "status": "issued",
                        "certificate_id": result.get("credential_UID"),
                        "verification_url": result.get("credential_url") or result.get("credential_customURL"),
                        "failure_reason": False,
                    }
                )
                _logger.info(
                    "Issued CertifyMe certificate for partner_id=%s channel_id=%s -> %s",
                    cert.partner_id.id,
                    cert.channel_id.id,
                    cert.certificate_id,
                )
            except CertifyMeAPIError as exc:
                cert.write({"status": "failed", "failure_reason": str(exc)})
                _logger.error(
                    "CertifyMe issuance failed for partner_id=%s channel_id=%s: %s",
                    cert.partner_id.id,
                    cert.channel_id.id,
                    exc,
                )
            except Exception:
                # Deliberate blanket catch: this method is also invoked from
                # a cron job, where an unhandled exception on one record
                # must not stop the batch or vanish without a trace.
                _logger.exception(
                    "Unexpected error issuing CertifyMe certificate id=%s", cert.id
                )
                cert.write({"status": "failed", "failure_reason": "Internal error — see server logs."})

    @api.model
    def _cron_process_pending(self):
        pending = self.search([("status", "=", "pending")])
        if pending:
            pending.action_process()

    @api.model
    def get_or_create_pending(self, partner, channel, slide_channel_partner=None):
        existing = self.search(
            [("partner_id", "=", partner.id), ("channel_id", "=", channel.id)], limit=1
        )
        if existing:
            return existing
        return self.create(
            {
                "partner_id": partner.id,
                "channel_id": channel.id,
                "slide_channel_partner_id": slide_channel_partner.id if slide_channel_partner else False,
                "status": "pending",
            }
        )
