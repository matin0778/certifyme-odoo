import logging

from odoo import models

_logger = logging.getLogger(__name__)


class SlideChannelPartner(models.Model):
    """
    Extends Odoo eLearning's per-(learner, course) enrollment record.

    _post_completion_update_hook() is website_slides' own purpose-built
    extension point, called by _recompute_completion() exactly once, only
    on the recordset that just transitioned into fully completed (see
    slide_channel.py) — the same role COURSE_PASSING_STATUS_UPDATED plays
    in Open edX or the gradebook event in Sakai. An earlier version of
    this module assumed a plain boolean 'completed' field existed on this
    model and planned to override write() to watch it; that field does
    not exist in Odoo 18 (confirmed by actually installing and querying
    it) — member_status/completion are the real fields, and this hook is
    the real, intended trigger point.
    """

    _inherit = "slide.channel.partner"

    def action_certifyme_manual_issue(self):
        """Manual issuance button — mirrors an instructor 'Issue Certificate' click, independent of auto-issue."""
        Certificate = self.env["certifyme.certificate"].sudo()
        for scp in self:
            if not scp.partner_id:
                continue
            cert = Certificate.get_or_create_pending(scp.partner_id, scp.channel_id, scp)
            if cert.status == "pending":
                cert.action_process()

    def _post_completion_update_hook(self, completed=True):
        result = super()._post_completion_update_hook(completed=completed)

        if completed:
            auto_issue = (
                self.env["ir.config_parameter"].sudo().get_param("certifyme_elearning.auto_issue", "True")
            )
            if auto_issue in ("True", "1", True):
                Certificate = self.env["certifyme.certificate"].sudo()
                for scp in self:
                    if not scp.partner_id:
                        continue
                    try:
                        Certificate.get_or_create_pending(scp.partner_id, scp.channel_id, scp)
                    except Exception:
                        # Must not break the completion-recompute flow that
                        # triggered this hook (which runs for real students
                        # finishing real courses).
                        _logger.exception(
                            "Failed to queue CertifyMe certificate for partner_id=%s channel_id=%s",
                            scp.partner_id.id,
                            scp.channel_id.id,
                        )

        return result
