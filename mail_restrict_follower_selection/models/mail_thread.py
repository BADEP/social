from odoo import models
from odoo.tools import config
from odoo.tools.safe_eval import safe_eval

from ..utils import _id_get


class MailThread(models.AbstractModel):
    _inherit = "mail.thread"

    def _message_get_suggested_recipients_batch(
        self,
        reply_discussion=False,
        reply_message=None,
        no_create=True,
        primary_email=False,
        additional_partners=None,
    ):
        result = super()._message_get_suggested_recipients_batch(
            reply_discussion=reply_discussion,
            reply_message=reply_message,
            no_create=no_create,
            primary_email=primary_email,
            additional_partners=additional_partners,
        )
        test_condition = config["test_enable"] and not self.env.context.get(
            "test_restrict_follower"
        )
        if test_condition or self.env.context.get("no_restrict_follower"):
            return result
        domain = self.env[
            "mail.followers.edit"
        ]._mail_restrict_follower_selection_get_domain()
        eval_domain = safe_eval(
            str(domain),
            context={"ref": lambda str_id: _id_get(self.env, str_id)},
        )
        partner_ids = {
            recipient["partner_id"]
            for recipients in result.values()
            for recipient in recipients
            if recipient.get("partner_id")
        }
        allowed_partner_ids = set(
            self.env["res.partner"]
            .search([("id", "in", list(partner_ids))] + eval_domain)
            .ids
        )
        for res_id, recipients in result.items():
            result[res_id] = [
                recipient
                for recipient in recipients
                if not recipient.get("partner_id")
                or recipient["partner_id"] in allowed_partner_ids
            ]
        return result
