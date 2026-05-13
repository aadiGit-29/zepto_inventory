# Zepto Inventory & Stock Management System - Testing Documentation

This document outlines the testing policy, test scenarios, and specific test cases for the Zepto Inventory Management System. It is intended for quality assurance (QA) and manual testing purposes.

## 1. Roles and Permissions Matrix
To properly test the system, verify that role-based access controls (RBAC) work as intended. The system has three roles: `admin`, `manager`, and `staff`.

| Module \ Role | Admin | Manager | Staff |
| --- | --- | --- | --- |
| **Authentication** | Login / Logout | Login / Logout | Login / Logout |
| **Dashboard** | Full Access | Full Access | Full Access |
| **Products** | Add/Edit/Delete/View | Add/Edit/View (No Delete) | List/View Only |
| **Categories** | Add/Edit/Delete/View | Add/Edit/View (No Delete) | List/View Only |
| **Suppliers** | Add/Edit/Delete/View | Add/Edit/View (No Delete) | List/View Only |
| **Purchases** | Full Access | Full Access | No Access |
| **Sales** | Full Access | Full Access | Full Access |
| **Reports** | Full Access | Full Access | No Access |
| **Users Mgmt** | Full Access | Can only manage `staff` | No Access |
| **Profile** | Full Access | Full Access | Full Access |

---

## 2. Test Scenarios and Test Cases

### 2.1 Authentication & Profile Management
- **TC-AUTH-01:** Verify that a user can log in with valid credentials.
- **TC-AUTH-02:** Verify that submitting invalid credentials appropriately displays a `danger` flash message.
- **TC-AUTH-03:** Verify that unauthenticated users navigating directly to internal routes (e.g., `/dashboard`) are redirected to `/login`.
- **TC-AUTH-04:** Verify that a user can successfully update their `full_name` and `email` properties in `/profile`.
- **TC-AUTH-05:** Verify that a user can change their password successfully, and the old password fails on the next login.
- **TC-AUTH-06:** Verify logging out clears the session completely preventing browser back-button access.

### 2.2 Roles & Access Control Enforcement
- **TC-RBAC-01:** Log in as `staff`, attempt to navigate manually to `/users`, `/reports`, or `/purchases/add`. Ensure they are redirected and shown an "Access denied" flash message.
- **TC-RBAC-02:** Log in as `manager`, attempt to delete a product via direct URL (e.g., POST `/products/delete/<id>`). Ensure they are denied.
- **TC-RBAC-03:** Log in as `manager`, attempt to create an `admin` user or reset an `admin` user's password. Ensure the system blocks this operation.
- **TC-RBAC-04:** Log in as `manager`, attempt to toggle the status or edit another `manager`. Ensure this is restricted exclusively to managing `staff`.

### 2.3 Products & Stock Adjustments
- **TC-PROD-01:** Add a new product. Verify it correctly inserts into the product list and a stock movement (Initial stock entry) is generated in the DB.
- **TC-PROD-02:** Edit an existing product. Modify the `available_quantity` manually and verify a `manual_edit` stock movement is accurately captured.
- **TC-PROD-03:** Attempt to delete a product (as Admin). Verify it is entirely removed from the grid.
- **TC-PROD-04:** Navigate to the product view page `/products/view/<id>`. Verify that movement history and metadata are accurately fetched.
- **TC-PROD-05:** Execute product filtering via Search term, Category selection, and Stock Status (Low stock, Out of stock). Ensure accurate subset rendering.

### 2.4 Categories & Suppliers
- **TC-CAT-01:** Add a new category and verify it appears on the categories list.
- **TC-CAT-02:** Edit an existing category and verify updates reflect immediately.
- **TC-CAT-03:** Attempt to delete a category that contains active linked products. Verify the transaction fails with a contextual warning message.
- **TC-CAT-04:** Perform CRUD operations on Suppliers, ensuring identical validations hold true.

### 2.5 Purchases (Inbound Inventory Flow)
- **TC-PURCH-01:** Generate a new purchase order. Select quantities and per-unit costs for multiple products. Verify the overall order aggregate updates accurately.
- **TC-PURCH-02:** Verify the newly created Purchase Order is listed with a strictly `pending` status.
- **TC-PURCH-03:** Click 'Receive' on the pending purchase order. Verify that stock volumes across the relevant products are automatically mathematically incremented.
- **TC-PURCH-04:** Navigate to `/stock-movements` to confirm a `purchase` referenced movement exists corroborating the received stock.

### 2.6 Sales (Outbound Inventory Flow)
- **TC-SALE-01:** Create a new sale order. Assign items, and verify that processing the sale actively deducts from the product's available quantity logic.
- **TC-SALE-02:** Attempt completing a sale mapping a higher purchase quantity than the `available_quantity` available. Validate that an "Insufficient stock" exception blocks the cart checkout.
- **TC-SALE-03:** Validate that finalized sales appear synchronously in `/sales` correctly mapping the `sold_by_name`.
- **TC-SALE-04:** Cross-index `stock_movements` to corroborate that an accurately quantified `sale` movement was cataloged.

### 2.7 Automated Alerts & Dashboard Metrics
- **TC-DASH-01:** Manually recalculate the Total Value, Low Stock counts, and Out of Stock elements on the Dashboard. Align visually presented values against active Database variables.
- **TC-DASH-02:** Systematically decrement a product's available stock below defined `reorder_level`. Confirm an explicit red flag activates on the `/alerts` layout.
- **TC-DASH-03:** Append fresh Purchase/Sale tickets and verify immediate cascading onto the respective Dashboard Recent Activity components.

### 2.8 Analytical Reports Verification
- **TC-REP-01:** Access `/reports` as Admin/Manager. Manually aggregate the logic powering Top Selling Products.
- **TC-REP-02:** Contrast Inventory Valuation modules against global totals scaling `mrp_value` vs `selling_value`.
- **TC-REP-03:** Inspect console / browser networks for RESTful API stability fetching data bounds for `api/stock-chart` and `api/sales-trend`.

---

## 3. Data Integrity & Negative Cases Testing
- Form limit thresholds testing (e.g., unusually large numbers into qty parameters).
- Input field sanitization: Provide single quotes ` ' ` or basic SQL injection phrases (` ; DROP TABLE products; --`) to ensure parameterized routines accurately reject malformation.
- Disarm HTML inputs containing standard front-end modifiers by testing API bypassing on negative integers impacting numeric variables (`available_quantity` etc).
