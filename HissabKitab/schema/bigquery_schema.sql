-- ============================================================
-- HissabKitab CRM — BigQuery schema
-- Replace `hissabkitab` with your BQ_DATASET if different.
-- Every table has a generated STRING `_id` primary key column,
-- which plays the role the Sheet's physical row number used to
-- play (see bigquery_client.py's docstring for why).
-- ============================================================

CREATE SCHEMA IF NOT EXISTS `hissabkitab`;

-- 01_Enquiry_Master
CREATE TABLE IF NOT EXISTS `hissabkitab.enquiry_master` (
  _id STRING NOT NULL,
  `Enq Key` STRING,
  `Enquiry_Number` STRING,
  `Enq Date` DATE,
  `Sales Person` STRING,
  `Sales Person_Email` STRING,
  `Enquiry Source` STRING,
  `Client Name` STRING,
  `Customer_ID` STRING,
  `Contact Person` STRING,
  `Phone Number` STRING,
  `Email` STRING,
  `Status` STRING,
  `Market Search` STRING,
  `Created By` STRING,
  `Created Timestamp` TIMESTAMP,
  `Last Edit Date` TIMESTAMP
);

-- 02_Enquiry_Payload
CREATE TABLE IF NOT EXISTS `hissabkitab.enquiry_payload` (
  _id STRING NOT NULL,
  `EnqSubKey` STRING,
  `Enquiry Payload Key` STRING,
  `Enq Key` STRING,
  `Enquiry_Number` STRING,
  `Sales Person` STRING,
  `Enquiry Source` STRING,
  `Customer_ID` STRING,
  `Client Name` STRING,
  `Contact Person` STRING,
  `Phone Number` STRING,
  `Email` STRING,
  `Pickup City` STRING,
  `Pickup State` STRING,
  `Pickup_Location` STRING,
  `Drop City` STRING,
  `Drop State` STRING,
  `Drop_Location` STRING,
  `Required Date of Pickup` DATE,
  `Required Date of Delivery` DATE,
  `Payload_Type` STRING,
  `Payload Number_of_Vehicles/Cars/Machines` NUMERIC,
  `Recommended Carrier/Truck Type` STRING,
  `Recommended Carrier/Truck Variant` STRING,
  `Number of Carrier/Trucks Required` NUMERIC,
  `Dimension_type` STRING,
  `weight (in Tons)` NUMERIC,
  `Distance` NUMERIC,
  `TAT_In Days` NUMERIC,
  `Truck/Carrier_Status` STRING,
  `Market Groups` STRING,
  `Remarks if Any` STRING,
  `Created_By` STRING,
  `Created_Timestamp` TIMESTAMP,
  `Last Edit TimeStamp` TIMESTAMP
);

-- 03_Trip_Master_Daily_Register
CREATE TABLE IF NOT EXISTS `hissabkitab.trip_master_daily_register` (
  _id STRING NOT NULL,
  `Trip Key` STRING,
  `Date` DATE,
  `Vehicle No` STRING,
  `Vehicle Size` STRING,
  `Client Name` STRING,
  `Pickup from` STRING,
  `Same Day Drop Location` STRING,
  `Reporting Status` STRING,
  `Loading Status` STRING,
  `Freight` NUMERIC,
  `Loading Unloading Expense` NUMERIC,
  `Net Freight` NUMERIC,
  `Kms` NUMERIC,
  `GP` NUMERIC,
  `Per KM GP` NUMERIC,
  `Driver Advance` NUMERIC,
  `RDBC` STRING,
  `Bill No` STRING,
  `Payment` STRING,
  `Remarks` STRING,
  `Sync Status` STRING
);

-- 05_HPCL
CREATE TABLE IF NOT EXISTS `hissabkitab.hpcl` (
  _id STRING NOT NULL,
  `S.No.` STRING, `Txn ID` STRING, `Terminal ID` STRING, `Merchant ID` STRING, `BatchID / ROC` STRING,
  `Retail Outlet Name` STRING, `Retail Outlet Address` STRING, `Retail Outlet Location` STRING,
  `Retail Outlet City` STRING, `Retail Outlet District` STRING, `Retail Outlet State` STRING,
  `Retail Outlet PIN Code` STRING, `Retail Outlet PAN` STRING, `Credit/Debit` STRING,
  `Account Number` STRING, `Mobile No.` STRING, `Vehicle No./Card Identifier` STRING,
  `Txn Date and Time` TIMESTAMP, `Txn Date` DATE, `Txn Type` STRING, `Source` STRING, `Product` STRING,
  `Price` NUMERIC, `Volume(Ltr.)` NUMERIC, `Service Charge` NUMERIC, `Amount` NUMERIC, `Discount` NUMERIC,
  `Odometer Reading` NUMERIC, `Closing Balance` NUMERIC, `Status` STRING
);

-- 06_Payments (repurposed as the credit/debit + billing ledger, "Hissab Ledger")
CREATE TABLE IF NOT EXISTS `hissabkitab.hissab_ledger` (
  _id STRING NOT NULL,
  `Payment_Key` STRING, `Trip_Key` STRING, `Customer_Key` STRING, `Payment_Date` DATE,
  `Payment_Type` STRING, `Amount` NUMERIC, `Payment_Mode` STRING, `Bank` STRING,
  `Transaction_No` STRING, `Invoice_No` STRING, `Billing Entry` STRING, `Payload Keys` STRING,
  `Remarks` STRING
);

-- 07_Geotracker
CREATE TABLE IF NOT EXISTS `hissabkitab.geotracker` (
  _id STRING NOT NULL,
  `Vehicle` STRING, `Total Movement (kms)` NUMERIC, `Start Location` STRING, `End Location` STRING,
  `Start Time` TIMESTAMP, `End Time` TIMESTAMP, `Work Hours ([h]:mm:ss)` STRING,
  `Overspeed Events` NUMERIC, `Long Halt Events` NUMERIC, `Harsh Braking Events` NUMERIC,
  `Door Open Events` NUMERIC, `No Data Events` NUMERIC, `Halt Duration ([h]:mm:ss)` STRING,
  `Move Duration ([h]:mm:ss)` STRING, `No Data Duration ([h]:mm:ss)` STRING,
  `No Data Navigation Distance (kms)` NUMERIC, `Total Movement With ND Distance (kms)` NUMERIC
);

-- 08_FastTag
CREATE TABLE IF NOT EXISTS `hissabkitab.fasttag` (
  _id STRING NOT NULL,
  `Transaction Date Time` TIMESTAMP, `Processed Date Time` TIMESTAMP, `Licence Plate No` STRING,
  `Tag Account No.` STRING, `Group` STRING, `Activity` STRING, `Plaza Code` STRING,
  `Transaction Description` STRING, `Unique Transaction ID` STRING, `Amount(CR)` NUMERIC, `Amount(DR)` NUMERIC
);

-- 09_Vehicle Master
CREATE TABLE IF NOT EXISTS `hissabkitab.vehicle_master` (
  _id STRING NOT NULL,
  `Vehicle No` STRING, `Complete Number` STRING, `SiZE` STRING, `Type` STRING, `Vehicle_Type` STRING,
  `Company Name` STRING, `Capacity` STRING, `Route_Zone` STRING, `Loading/Status` STRING,
  `Vehicle Owner` STRING, `Loaded By` STRING, `Rate` NUMERIC, `Freight` NUMERIC, `Advance` NUMERIC
);

-- 10_Customer_Master
CREATE TABLE IF NOT EXISTS `hissabkitab.customer_master` (
  _id STRING NOT NULL,
  `Client_ID` STRING, `Client_Name` STRING, `Status` STRING, `Entity Type` STRING,
  `Preferred Primary Contact` STRING, `Billing Attention` STRING, `Billing Address` STRING,
  `Billing City` STRING, `Billing State` STRING, `Billing zipCode` STRING, `Billing Phone` STRING,
  `Billing Email` STRING, `GSTIN` STRING, `PAN Number` STRING, `Preferred Payment Terms` STRING,
  `Website` STRING, `Client Creation TimeStamp` TIMESTAMP, `Client Creation User Email` STRING,
  `Last Edited On` TIMESTAMP
);

-- 11_Customer_Child
CREATE TABLE IF NOT EXISTS `hissabkitab.customer_child` (
  _id STRING NOT NULL,
  `ContactID` STRING, `Client_ID` STRING, `Client_Name` STRING, `Contact Name` STRING,
  `Department` STRING, `Contact Designation` STRING, `Contact Mobile01` STRING, `Contact Mobile02` STRING,
  `Contact Email01` STRING, `Contact Email02` STRING, `Contact Type` STRING,
  `Contact Creation TimeStamp` TIMESTAMP, `Contact Created by` STRING, `Last Edited On` TIMESTAMP
);

-- 12_Master_Dropdown (City | State | Market Group | Employee Name | Employee Email)
CREATE TABLE IF NOT EXISTS `hissabkitab.master_dropdown` (
  _id STRING NOT NULL,
  `City` STRING, `State` STRING, `Market Group` STRING, `Employee Name` STRING, `Employee Email` STRING
);

-- 13_Trip_Payload_Map (many-to-many junction)
CREATE TABLE IF NOT EXISTS `hissabkitab.trip_payload_map` (
  _id STRING NOT NULL,
  `TripPayloadKey` STRING, `Trip Key` STRING, `Enquiry Payload Key` STRING,
  `Allocated_Quantity` NUMERIC, `Created_By` STRING, `Created_Timestamp` TIMESTAMP
);

-- 14_Geocode_Cache
CREATE TABLE IF NOT EXISTS `hissabkitab.geocode_cache` (
  _id STRING NOT NULL,
  `Place` STRING, `Lat` NUMERIC, `Lng` NUMERIC
);

-- NEW: users table for front-end auth + admin/user role control
CREATE TABLE IF NOT EXISTS `hissabkitab.users` (
  _id STRING NOT NULL,
  `email` STRING NOT NULL,
  `password_hash` STRING NOT NULL,
  `name` STRING,
  `role` STRING,       -- 'admin' | 'user'
  `active` BOOL
);
