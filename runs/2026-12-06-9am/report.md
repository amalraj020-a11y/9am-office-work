# Amala Office Report — 2026-12-06-9am

- Business: Kings Service Apartment
- Official source: https://chennaiserviceapartments.com/
- Public email: info@staykings.com
- Evidence: official website fetched and identity-checked successfully
- Hypothesis: small business enquiries may require manual qualification, routing, missing-detail follow-up, and status tracking. This is a hypothesis to validate with the business.
- Solution: An AI-assisted enquiry qualification workflow that extracts the request type, location, urgency, and missing fields, then produces a structured lead and draft follow-up.
- Inputs: Public website enquiry or booking text, customer name and contact details, requested service, location, and preferred date or slot.
- Processing: Validate required fields, classify intent and urgency, extract service and location, detect missing information, and route the enquiry for follow-up.
- Outputs: A structured lead record, priority score, missing-information checklist, routing suggestion, and draft response for review.
- Expected value: Less manual triage, faster follow-up, more consistent records, and fewer incomplete bookings.
- Model: Ollama qwen3:4b
- OpenClaw: checked by the GitHub workflow before execution
- Prototype: runs/2026-12-06-9am/prototype
- Tests: PASS — 3 automated tests
- Outreach: draft prepared; cloud Gmail credentials are not configured
- Actual paid API cost: ₹0
- Source fallback notes: Shuchi Laundry: already processed; GoCaters: already processed; Doorstep Fix: already processed; MobileMistri: already processed; Viva Laundry: already processed; EasyLaundry: already processed; MyKhana: already processed; Sri Sankara Vidyalaya Matriculation Higher Secondary School: identity check failed; Ammayi Eye Hospital: public email not shown on official site; Black Box: identity check failed; Lakshmi Nest: official URL is not HTTPS; G. R. Hospital & Fertility Centre: official URL is not HTTPS; Christudas Orthopaedic Speciality Hospital: public email not shown on official site; Diana Nursery & Primary School: official URL is not HTTPS; Dr.Agarwal's Eye Hospital Ltd., Anna Nagar: public email not shown on official site; National Public School: public email not shown on official site; MIOT Hospital Blood Bank: official URL is not HTTPS; The Institute of Child Health and Hospital for Children's Blood Bank: fetch failed; Ducen IT: identity check failed; Pandian Computers Chennai: fetch failed; சட்ட பஞ்சாயத்து இயக்கம்: identity check failed; City Tower Hospitals: official URL is not HTTPS; K.J. Hospital: official URL is not HTTPS; Shanthi Tailors Pvt Ltd: fetch failed; Madras Medical Mission Hospital - Institute of Cardio Vascular Diseases: official URL is not HTTPS

## Draft email

Subject: Idea to streamline Kings Service Apartment enquiries

Hello Kings Service Apartment team,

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
