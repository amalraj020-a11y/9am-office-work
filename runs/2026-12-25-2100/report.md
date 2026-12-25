# Amala Office Report — 2026-12-25-2100

- Business: Hotel Maurya
- Official source: https://www.hotelmaurya.com/
- Public email: reservations@hotelmaurya.com
- Evidence: official website fetched and identity-checked successfully
- Hypothesis: small business enquiries may require manual qualification, routing, missing-detail follow-up, and status tracking. This is a hypothesis to validate with the business.
- Solution: An AI-assisted enquiry qualification workflow that extracts the request type, location, urgency, and missing fields, then produces a structured lead and suggested follow-up.
- Inputs: Public website enquiry or booking text, customer name and contact details, requested service, location, and preferred date or slot.
- Processing: Validate required fields, classify intent and urgency, extract service and location, detect missing information, and route the enquiry for follow-up.
- Outputs: A structured lead record, priority score, missing-information checklist, routing suggestion, and suggested response.
- Expected value: Less manual triage, faster follow-up, more consistent records, and fewer incomplete bookings.
- Model: Ollama qwen3:4b
- OpenClaw: checked by the GitHub workflow before execution
- Prototype: runs/2026-12-25-2100/prototype
- Tests: PASS — 3 automated tests
- Outreach: awaiting verified automated delivery result
- Actual paid API cost: ₹0
- Source fallback notes: Viva Laundry: already processed; EasyLaundry: already processed; MyKhana: already processed; Shuchi Laundry: already processed; GoCaters: already processed; Doorstep Fix: already processed; MobileMistri: already processed; Thrillophilia.com: public email not shown on official site; Orchid-tree: public email not shown on official site; Hotel Empark: identity check failed; M S Ramaiah University of Applied Sciences: public email not shown on official site; Modicare DP Vijayanagar: official URL is not HTTPS

## Initial outreach message

Subject: Idea to streamline Hotel Maurya enquiries

Hello Hotel Maurya team,

I reviewed the enquiry and service information on your public website. A possible opportunity—subject to your confirmation—is automatically sorting incoming requests by service, location, urgency, preferred time, and missing details. Multimax prepared a small prototype using synthetic data only. If useful, I can share a short demonstration.

Regards,
Amala
Multimax

## Test output

```
test_general_enquiry (test_qualify.QualificationTests.test_general_enquiry) ... ok
test_missing_fields (test_qualify.QualificationTests.test_missing_fields) ... ok
test_urgent_booking (test_qualify.QualificationTests.test_urgent_booking) ... ok

----------------------------------------------------------------------
Ran 3 tests in 0.001s

OK
```
