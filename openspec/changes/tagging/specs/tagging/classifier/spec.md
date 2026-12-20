# Spec Delta

## Purpose

AI tags contacts automatically from the business's tag descriptions.

## ADDED Requirements

### Requirement: Runs after customer messages
A classify job SHALL be queued after each inbound customer message; bursts within the debounce window SHALL produce one run.

#### Scenario: One message
- **WHEN** customer sends "Do you have iPhone 16 Pro?"
- **THEN** one `classify_contact` job runs within ~20 s; contact gets "Electronics" (and "iPhone 16" if defined) if confident

#### Scenario: Burst
- **WHEN** customer sends 4 messages in 10 s
- **THEN** one run using all 4

#### Scenario: Outbound only
- **WHEN** agent or staff sends a message
- **THEN** no job

### Requirement: Confidence threshold
Classifier SHALL change tags only when confidence ≥ threshold (default 0.8).

#### Scenario: Low confidence
- **WHEN** model returns "Fashion" at 0.55
- **THEN** no change; run logged `applied=[]`

#### Scenario: Remove AI tag
- **WHEN** model says AI-added "Fashion" no longer applies at 0.9
- **THEN** removed

### Requirement: Respect manual tags
Classifier SHALL never remove user-added tags nor re-add tags a user removed from that contact.

#### Scenario: User tag kept
- **WHEN** model suggests removing a `source=user` tag
- **THEN** ignored

### Requirement: Auto-tagging switch
Admin SHALL turn auto-tagging on/off per business; independent of AI reply switches.

#### Scenario: Off
- **WHEN** auto-tagging off and customer messages
- **THEN** no job

#### Scenario: AI replies off
- **WHEN** chat AI reply switched off, auto-tagging on
- **THEN** classifier still runs

### Requirement: Failures
Failures SHALL not affect messaging; retry up to 3 times, then log failed.

#### Scenario: LLM down
- **WHEN** provider errors 3 times
- **THEN** run `failed`; tags unchanged; inbox unaffected

### Requirement: Business isolation
Classifier SHALL see only the contact's own business tags and messages.

#### Scenario: Other business tags
- **WHEN** classifier runs for A's contact
- **THEN** prompt contains only A's tags; result tag ids not in A are dropped
