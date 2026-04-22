from __future__ import annotations

from legal_aid_bot.guardrails import LEGAL_DISCLAIMER
from legal_aid_bot.schemas import DraftRequest, DraftResponse


SUPPORTED_DRAFTS = {
    "affidavit": {"deponent_name", "address", "facts", "purpose", "place", "date"},
    "legal_notice": {
        "sender_name",
        "recipient_name",
        "subject",
        "facts",
        "relief_sought",
        "deadline_days",
        "date",
    },
    "rental_agreement": {
        "landlord_name",
        "tenant_name",
        "property_address",
        "monthly_rent",
        "security_deposit",
        "start_date",
        "term_months",
        "notice_period",
    },
    "police_complaint": {
        "complainant_name",
        "incident_date",
        "incident_place",
        "facts",
        "requested_action",
    },
    "bail_application": {
        "accused_name",
        "court_name",
        "case_reference",
        "facts",
        "grounds",
        "relief_sought",
    },
}


def generate_draft(request: DraftRequest) -> DraftResponse:
    document_type = request.document_type.strip().lower()
    if document_type not in SUPPORTED_DRAFTS:
        supported = ", ".join(sorted(SUPPORTED_DRAFTS))
        raise ValueError(f"Unsupported document type '{request.document_type}'. Supported values: {supported}.")

    missing = sorted(field for field in SUPPORTED_DRAFTS[document_type] if not request.fields.get(field))
    if missing:
        raise ValueError(f"Missing required fields for {document_type}: {', '.join(missing)}.")

    builder = {
        "affidavit": _build_affidavit,
        "legal_notice": _build_legal_notice,
        "rental_agreement": _build_rental_agreement,
        "police_complaint": _build_police_complaint,
        "bail_application": _build_bail_application,
    }[document_type]

    title, body = builder(request.fields)
    return DraftResponse(
        title=title,
        body=body,
        disclaimer=LEGAL_DISCLAIMER,
        document_type=document_type,
    )


def _build_affidavit(fields: dict[str, str]) -> tuple[str, str]:
    title = f"Affidavit of {fields['deponent_name']}"
    body = f"""AFFIDAVIT

I, {fields['deponent_name']}, residing at {fields['address']}, do hereby solemnly affirm and state as follows:

1. I am competent to swear this affidavit and I am filing it for the purpose of {fields['purpose']}.
2. The relevant facts are as follows:
{fields['facts']}
3. The statements made above are true to my knowledge and belief.

Verified at {fields['place']} on {fields['date']}.

Signature of Deponent
"""
    return title, body


def _build_legal_notice(fields: dict[str, str]) -> tuple[str, str]:
    title = f"Legal Notice: {fields['subject']}"
    body = f"""LEGAL NOTICE

Date: {fields['date']}

From:
{fields['sender_name']}

To:
{fields['recipient_name']}

Subject: {fields['subject']}

Sir/Madam,

Under instructions from my client, I state the following:

1. Facts:
{fields['facts']}

2. Relief sought:
{fields['relief_sought']}

You are hereby called upon to comply within {fields['deadline_days']} days from receipt of this notice, failing which appropriate legal remedies may be pursued.

Sincerely,
{fields['sender_name']}
"""
    return title, body


def _build_rental_agreement(fields: dict[str, str]) -> tuple[str, str]:
    title = f"Rental Agreement for {fields['property_address']}"
    body = f"""RENTAL AGREEMENT

This rental agreement is made between {fields['landlord_name']} (Landlord) and {fields['tenant_name']} (Tenant).

1. Property: {fields['property_address']}
2. Monthly rent: {fields['monthly_rent']}
3. Security deposit: {fields['security_deposit']}
4. Start date: {fields['start_date']}
5. Term: {fields['term_months']} months
6. Notice period for termination: {fields['notice_period']}

The Tenant shall use the premises for lawful residential purposes and comply with the applicable law and house rules.

Landlord Signature: __________________
Tenant Signature: __________________
"""
    return title, body


def _build_police_complaint(fields: dict[str, str]) -> tuple[str, str]:
    title = f"Police Complaint by {fields['complainant_name']}"
    body = f"""To,
The Station House Officer

Subject: Complaint regarding incident dated {fields['incident_date']}

I, {fields['complainant_name']}, respectfully submit the following complaint.

1. Date of incident: {fields['incident_date']}
2. Place of incident: {fields['incident_place']}
3. Facts:
{fields['facts']}
4. Requested police action:
{fields['requested_action']}

I request that my complaint be recorded and appropriate action be taken in accordance with law.
"""
    return title, body


def _build_bail_application(fields: dict[str, str]) -> tuple[str, str]:
    title = f"Bail Application Notes for {fields['accused_name']}"
    body = f"""IN THE COURT OF {fields['court_name']}

Re: {fields['case_reference']}

Applicant/Accused: {fields['accused_name']}

Facts:
{fields['facts']}

Grounds for bail:
{fields['grounds']}

Relief sought:
{fields['relief_sought']}

These notes are intended to support preparation of a first draft for legal review.
"""
    return title, body

