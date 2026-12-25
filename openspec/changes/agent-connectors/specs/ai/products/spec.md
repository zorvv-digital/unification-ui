# Spec Delta

## Purpose

Products and prices the AI may quote.

## ADDED Requirements

### Requirement: Product catalogue
A permitted member SHALL add products with name, price in AED, description, category, image and on/off, up to 5,000.

#### Scenario: Added
- **WHEN** a product is saved
- **THEN** the AI can find it in the next chat

#### Scenario: Switched off
- **WHEN** a product is off
- **THEN** the AI can't see it

#### Scenario: No permission
- **WHEN** a salesperson without "Edit knowledge" edits a product
- **THEN** `403`; the UI is read-only

#### Scenario: Limit
- **WHEN** 5,000 products exist and one more is added
- **THEN** `403 limit_reached` with a clear message

### Requirement: CSV import
Import SHALL save the valid rows and list each invalid row with its reason.

#### Scenario: Mixed file
- **WHEN** a file has 197 valid rows and 3 with a wrong price
- **THEN** 197 are saved and the 3 rows are listed with reasons

#### Scenario: Over limit
- **WHEN** a file adds 300 new products and the business has room for 120
- **THEN** `403 limit_reached` before anything is saved; the message shows both numbers

#### Scenario: Not a CSV
- **WHEN** the file can't be read as CSV
- **THEN** nothing is saved; the message says to use the template

### Requirement: AI looks up products
The AI SHALL get products only from the catalogue of its business.

#### Scenario: Typo
- **WHEN** the customer asks for "ipone 16"
- **THEN** iPhone 16 is found

#### Scenario: Other business
- **WHEN** the product exists only in business B
- **THEN** A's AI doesn't find it
