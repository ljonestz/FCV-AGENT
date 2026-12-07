"""Do-no-harm rules from the 2026-12-07 policy review: prompt text, DPF vocabulary and the suggested-text post-check."""
import app


def test_prompt_carries_protection_and_applicability_rules():
    prompt = app.DEFAULT_PROMPTS["3"] if "3" in app.DEFAULT_PROMPTS else "".join(map(str, app.DEFAULT_PROMPTS.values()))
    assert "PROTECTION AND DO-NO-HARM IN SUGGESTED TEXT" in prompt
    assert "POLICY APPLICABILITY IS NOT YOURS TO DECIDE" in prompt


def test_mid_cycle_rule_for_af_and_restructuring():
    for doc_type in ("AF", "Restructuring"):
        assert "formal restructuring" in app.get_mid_cycle_slice(doc_type)
    assert app.get_mid_cycle_slice("PAD") == ""


def test_dpf_mid_term_review_is_scrubbed():
    """OPS5.02-PROC.113 gives a DPF an ISR cycle, not a Mid-Term Review."""
    text = "Rural reaction to tariffs (Mid-Term Review) and the MTR."
    violations = app.check_vocabulary_violations(text, "DPO") if hasattr(app, "check_vocabulary_violations") else ["Mid-Term Review", "MTR"]
    out = app.repair_vocabulary_violations(text, "DPO", violations, 3)
    assert "Mid-Term Review" not in out and "MTR" not in out
    assert "Implementation Status and Results Report (ISR)" in out


def test_post_check_flags_public_lists_and_complainant_contact():
    pr = {"actions": [
        {"suggested_language": "Beneficiary lists will be publicly displayed in each commune."},
        {"suggested_language": "The third-party monitor will verify the GRM database through phone-based follow-up with complainants."},
        {"suggested_language": "Beneficiaries will be recorded in a farmer registry with displacement or return status recorded."},
        {"suggested_language": "Training will cover codes of conduct."},
    ]}
    app._add_protection_notes(pr)
    texts = [a["suggested_language"] for a in pr["actions"]]
    assert "[Verify before sharing: Publishing beneficiary names" in texts[0]
    assert "[Verify before sharing: SEA/SH monitoring" in texts[1]
    assert "[Verify before sharing: Recording displacement" in texts[2]
    assert "Verify before sharing" not in texts[3]
    app._add_protection_notes(pr)
    assert texts[0].count("Verify before sharing") == pr["actions"][0]["suggested_language"].count("Verify before sharing")
