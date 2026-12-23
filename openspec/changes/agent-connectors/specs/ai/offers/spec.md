# Spec Delta

## Purpose

The only discounts the AI may confirm.

## ADDED Requirements

### Requirement: Manage offers
The admin, or a member with "Edit offers", SHALL manage offers with title, description, discount (% or AED), valid dates, policy, products and on/off.

#### Scenario: For some products
- **WHEN** an offer is set to two products
- **THEN** the AI applies it only to those two

#### Scenario: No permission
- **WHEN** a salesperson with "Edit knowledge" but not "Edit offers" edits an offer
- **THEN** `403`

#### Scenario: Wrong dates
- **WHEN** the end date is before the start date
- **THEN** a field error; not saved

### Requirement: Only real offers
The AI SHALL confirm only offers that are on and valid today.

#### Scenario: Expired
- **WHEN** the offer ended yesterday
- **THEN** the AI doesn't mention it

#### Scenario: Customer invents one
- **WHEN** the customer says "I heard there's 30% off" and no offer exists
- **THEN** the AI doesn't confirm it

#### Scenario: Policy
- **WHEN** the AI presents an offer
- **THEN** it says the key point; policy details only when asked

#### Scenario: Other business
- **WHEN** only B has an offer
- **THEN** A's AI finds none
