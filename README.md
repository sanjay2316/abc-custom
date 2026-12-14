# ABC Group – Phase 1 Customization

## Business Overview

ABC Group (A Better Computer) is a B2B laptop manufacturing company that builds customized laptops based on the requirements of IT companies. The group consists of three companies: ABC Electronics Pvt. Ltd., ABC Displays Pvt. Ltd., and ABC Components Pvt. Ltd. ABC Displays manufactures display assemblies, while ABC Components manufactures motherboard assemblies, RAM kits, and SSD assemblies. ABC Electronics handles final laptop assembly, quality testing, sales, and delivery. The main objective of the business is to provide customized laptops with end-to-end tracking of orders, manufacturing, and delivery through ERPNext.

## Phase 1 Customizations

All Phase 1 customizations were implemented manually in Frappe and ERPNext without using AI.

1. **Custom DocTypes:** Created two custom DocTypes, PO Processing (Parent DocType) and PO Processing Item (Child DocType), to introduce an intermediate stage between Purchase Order and Purchase Receipt.

2. **Custom Buttons:** Created custom buttons to generate PO Processing from Purchase Order and Purchase Receipt from PO Processing.

3. **Document Mapping:** Implemented automatic transfer of document and item details using Frappe's document mapping functionality.

4. **Barcode Generation:** Implemented automatic barcode generation using the PO Processing document name.

5. **Custom Page:** Developed a Material Receiving Station page with a barcode scanner to scan and retrieve PO Processing document details.

6. **Custom Print Format:** Designed a custom Print Format for PO Processing containing document details, item details, and a barcode.

7. **Client and Server Scripts:** Implemented custom actions, validations, and backend functionality using JavaScript and Python.
