# Spec Delta

## Purpose

Business product catalog the agent searches for names, prices and stock.

## ADDED Requirements

### Requirement: Manage products
Admin or users with rule R7 SHALL create, edit, deactivate and list products.

#### Scenario: Create
- **WHEN** `POST /products {"name":"iPhone 16 128GB","price":"3399.00"}`
- **THEN** `201`; currency defaults `AED`; `active=true`

#### Scenario: No permission
- **WHEN** salesperson without R7 creates a product
- **THEN** `403`

#### Scenario: Bad price
- **WHEN** price negative or not a number
- **THEN** `422`

### Requirement: CSV import
The API SHALL import products from CSV, upserting by `sku` when present.

#### Scenario: Import
- **WHEN** CSV with 200 valid rows
- **THEN** 200 products created/updated; response counts created/updated/failed

#### Scenario: Bad rows
- **WHEN** 3 rows invalid
- **THEN** valid rows imported; `errors` lists row numbers + reasons

### Requirement: Product tools
The agent SHALL search and read only active products of its workspace.

#### Scenario: Search
- **WHEN** agent calls `search_products("iphone 16")`
- **THEN** ≤5 active matches with name, price, currency, in_stock, short description

#### Scenario: Inactive hidden
- **WHEN** product is inactive
- **THEN** not returned by tools

#### Scenario: Other business
- **WHEN** run of A calls `get_product(<B product id>)`
- **THEN** not found
