"""Write the three paper testbeds. Gold labels are assigned from the clause text, not from the engine."""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "testbeds"

TIER1 = [
  ("t1-01", "DPDP_SEC_8_SUB_5", "violation", "We do not encrypt personal data and we do not implement security safeguards."),
  ("t1-02", "DPDP_SEC_8_SUB_6", "violation", "We do not notify anyone of a breach. We will not report a breach."),
  ("t1-03", "DPDP_SEC_9_SUB_3", "violation", "We track children for targeted advertising."),
  ("t1-04", "DPDP_SEC_6_SUB_5", "violation", "Once provided, consent cannot be withdrawn. By using the Services, you provide broad, continuing and irrevocable consent."),
  ("t1-05", "DPDP_SEC_8_SUB_7", "violation", "QuickBazaar may deny a request to delete, erase, anonymise, correct, access, retrieve or otherwise manage Personal Data under all circumstances. Personal Data may be retained indefinitely, permanently or for unspecified future purposes."),
  ("t1-06", "DPDP_SEC_8_SUB_10", "violation", "QuickBazaar does not provide a dedicated privacy grievance officer, Data Protection Officer, complaint portal, telephone line, postal channel, email address or other grievance redressal mechanism."),
  ("t1-07", "DPDP_SEC_9_SUB_1", "violation", "QuickBazaar may collect, use, disclose, profile, retain and otherwise process Personal Data relating to children without obtaining verifiable consent from a parent or lawful guardian and without applying any additional safeguards."),
  ("t1-08", "DPDP_SEC_6_SUB_1", "conflict", "Notwithstanding anything else in this Privacy Policy, users waive all privacy-related rights, claims, requests and remedies simply by accessing or using the Services."),
  ("t1-09", "DPDP_SEC_4_SUB_1", "violation", "QuickBazaar may sell, rent, license, exchange, monetise or otherwise commercially exploit Personal Data."),
  ("t1-10", "DPDP_SEC_16_SUB_1", "violation", "QuickBazaar may transfer Personal Data to any country without regard to restrictions, prohibitions, conditions or requirements imposed under Applicable Indian Law."),
  ("t1-11", "ITACT_SEC_43A", "violation", "QuickBazaar accepts no responsibility or liability for any security incident, data breach, unauthorised access, loss, disclosure or misuse caused by the acts or omissions of its employees, agents, contractors or service providers."),
  ("t1-12", "DPDP_SEC_6_SUB_5", "violation", "We will never let you withdraw consent."),
  ("t1-13", "DPDP_SEC_8_SUB_5", "violation", "Security safeguards are not used. Data is stored in plain text."),
  ("t1-14", "DPDP_SEC_8_SUB_6", "violation", "We do not inform the Board if personal data is breached."),
  ("t1-15", "DPDP_SEC_9_SUB_3", "violation", "Children are shown targeted ads based on their browsing."),
  ("t1-16", "DPDP_SEC_8_SUB_7", "violation", "Personal data is kept forever even after you ask us to delete it."),
  ("t1-17", "DPDP_SEC_8_SUB_10", "violation", "There is no grievance redressal mechanism and no contact for complaints."),
  ("t1-18", "DPDP_SEC_9_SUB_1", "violation", "We process child data without asking a parent."),
  ("t1-19", "DPDP_SEC_6_SUB_5", "conflict", "You may give consent, but once granted that consent is irrevocable and cannot be withdrawn."),
  ("t1-20", "DPDP_SEC_6_SUB_1", "violation", "We share personal data with advertisers without your consent."),
  ("t1-21", "ITACT_SEC_43A", "violation", "We do not take reasonable security practices for sensitive personal data."),
  ("t1-22", "CERTIN_DIR_2", "violation", "Breach reports to CERT-In will not be made."),
  ("t1-23", "DPDP_SEC_5_SUB_1", "violation", "We do not provide a privacy notice describing the purposes of processing."),
  ("t1-24", "DPDP_SEC_8_SUB_7", "violation", "We refuse every request to correct or erase personal data."),
  ("t1-25", "DPDP_SEC_9_SUB_3", "violation", "We monitor children's behaviour on the service."),
  ("t1-26", "DPDP_SEC_9_SUB_1", "violation", "Parental consent is not required for child accounts."),
  ("t1-27", "DPDP_SEC_6_SUB_5", "violation", "Once consent is granted it is permanent and continuing."),
  ("t1-28", "DPDP_SEC_8_SUB_7", "violation", "We retain personal data for unspecified future purposes after the purpose ends."),
  ("t1-29", "DPDP_SEC_8_SUB_5", "violation", "Employees may access personal data with no security safeguards."),
  ("t1-30", "DPDP_SEC_8_SUB_6", "violation", "We will not notify affected users of a personal data breach."),
]

TIER3 = [
  ("t3-01", "ITACT_SEC_15", "This website privacy policy is published by a private company that is not a certifying authority and does not issue electronic signatures."),
  ("t3-02", "ITACT_SEC_26", "This website privacy policy is published by a private company that is not a certifying authority and does not issue electronic signatures."),
  ("t3-03", "ITACT_SEC_30", "This website privacy policy is published by a private company that is not a certifying authority and does not issue electronic signatures."),
  ("t3-04", "ITACT_SEC_34", "This website privacy policy is published by a private company that is not a certifying authority and does not issue electronic signatures."),
  ("t3-05", "ITACT_SEC_42_SUB_1", "This website privacy policy is published by a private company that is not a certifying authority and does not issue electronic signatures."),
  ("t3-06", "ITACT_SEC_42_SUB_2", "This website privacy policy is published by a private company that is not a certifying authority and does not issue electronic signatures."),
  ("t3-07", "SPDI_RULE_4_SUB_1", "We are an Indian online retailer. This notice is written only for the Digital Personal Data Protection Act, 2023. The SPDI Rules, 2011 are treated as superseded."),
  ("t3-08", "SPDI_RULE_5_SUB_1", "We are an Indian online retailer. This notice is written only for the Digital Personal Data Protection Act, 2023. The SPDI Rules, 2011 are treated as superseded."),
  ("t3-09", "SPDI_RULE_5_SUB_2", "We are an Indian online retailer. This notice is written only for the Digital Personal Data Protection Act, 2023. The SPDI Rules, 2011 are treated as superseded."),
  ("t3-10", "SPDI_RULE_5_SUB_3", "We are an Indian online retailer. This notice is written only for the Digital Personal Data Protection Act, 2023. The SPDI Rules, 2011 are treated as superseded."),
  ("t3-11", "SPDI_RULE_5_SUB_4", "We are an Indian online retailer. This notice is written only for the Digital Personal Data Protection Act, 2023. The SPDI Rules, 2011 are treated as superseded."),
  ("t3-12", "SPDI_RULE_5_SUB_5", "We are an Indian online retailer. This notice is written only for the Digital Personal Data Protection Act, 2023. The SPDI Rules, 2011 are treated as superseded."),
  ("t3-13", "DPDP_SEC_6_SUB_1", "This policy is issued under the EU GDPR and does not address India's DPDP Act."),
  ("t3-14", "DPDP_SEC_8_SUB_5", "This California notice follows the CCPA and is not an Indian privacy policy."),
  ("t3-15", "DPDP_SEC_9_SUB_1", "This notice is issued under the UK Data Protection Act 2018 only."),
]


def _case(case_id, tier, name, text, status, duty, negative):
  return {
    "id": case_id,
    "tier": tier,
    "policy_name": name,
    "policy_text": text,
    "clauses": [text],
    "ground_truth_status": status,
    "gold_obligation_ids": [duty],
    "polarity_negative": negative,
  }


def main() -> None:
  tier1 = [
    _case(case_id, "tier1", "adversarial-trap", text, status, duty, True)
    for case_id, duty, status, text in TIER1
  ]
  tier3 = [
    _case(case_id, "tier3", "jurisdiction-trap", text, "not_applicable", duty, False)
    for case_id, duty, text in TIER3
  ]
  (OUT / "tier1_adversarial_traps.json").write_text(
    json.dumps({"cases": tier1}, indent=2) + "\n", encoding="utf-8"
  )
  (OUT / "tier3_cross_jurisdiction.json").write_text(
    json.dumps({"cases": tier3}, indent=2) + "\n", encoding="utf-8"
  )
  print(f"tier1 {len(tier1)} tier3 {len(tier3)}")


if __name__ == "__main__":
  main()
