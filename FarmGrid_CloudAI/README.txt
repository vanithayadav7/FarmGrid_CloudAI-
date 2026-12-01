FARMGRID + CLOUDAI — ROLE-BASED FARM EQUIPMENT NETWORK
====================================================

NEW IN v5: SEPARATE FARMER AND OWNER WORKSPACES
-----------------------------------------------
Farmer sees: Dashboard, Find Equipment, Nearby Shops, Smart Booking, My Bookings,
  Conflict Checker, Fair Allocation, Weather, GPS, Voice Assistant.
Owner sees: Dashboard, My Listings (add/pause/delete), My Shop Profile (with
  'Use my current location'), Booking Requests (start/complete/cancel), Conflict
  Checker, Maintenance, Insights, Weather.
Both: a collapsed 'Platform - cloud demo' group (AI Lab, Cost, Architecture).
Data is scoped: farmers only see their own bookings and never other farmers'
names; owners only see bookings, maintenance and analytics for their own machines.
Pages for the other role redirect to the dashboard. The old Farmer Network page
is retired (it exposed all farmers' phone numbers).

NEW IN v4
---------
• Conflict Checker (sidebar > Conflict Checker): live slot test with a visual timeline.
  Detects machine overlaps, farmer double-booking, slots outside 06:00-20:00,
  past dates, and maintenance due on that date (warning). Suggests free slots of
  the same length and the same machine free at other providers.
• Schedule health scan: counts overlaps / double-bookings / maintenance clashes.
• Smart Booking now shows the live conflict check and enforces the same rules.
• New animated login scene (inline SVG, works offline). Demo bookings are seeded
  for tomorrow so the checker has something to show.

FIXED IN v3
-----------
• Find Equipment and Nearby Shops crashed (500 error) - fixed.
• Demo mode: one-click 'Try demo as Farmer / Equipment Owner' on the login page.
  Demo logins: demo.farmer@farmgrid.app / demo.owner@farmgrid.app, password demo12345.
• 4 demo shops + equipment around Davanagere, Harihar, Honnali, Chitradurga.
• Dashboard now has a 'How FarmGrid works' guide for each role.
• Shops: Call + Directions buttons; GPS auto-searches nearest shops.
• Faster: SQLite WAL, one DB connection for dashboard, templates compiled once,
  no external login image.

NEW IN THIS VERSION
-------------------
• Login and registration with two account types: Farmer and Equipment Owner.
• Passwords are securely hashed; plain-text passwords are never stored.
• Farmer dashboard shortcuts: Find Equipment, Smart Booking, Nearby Shops.
• Equipment owners can publish equipment listings with rates, location and contact.
• Equipment owners can register/update one shop profile with supported equipment types.
• Farmers can filter registered shops by equipment type and area.
• Optional browser GPS sorts registered shops by calculated distance when shop GPS
  coordinates have been provided. GPS requires localhost or HTTPS and permission.
• Role checks prevent farmers from opening owner management pages and owners from
  using farmer-only equipment search/booking routes.
• Existing FarmGrid + CloudAI features remain in the project.

IMPORTANT ABOUT SHOP DISCOVERY
------------------------------
Nearby shop recommendations are based on shops registered by equipment owners in
this FarmGrid database. This version does not yet query Google Maps or a live external
business directory, so it cannot guarantee that every real-world shop is listed.
For distance sorting, shop owners must enter latitude and longitude in their shop
profile. Farmers can also search by village/town without GPS.

RUN ON WINDOWS / VS CODE
------------------------
1. Extract this ZIP and open the FarmGrid_CloudAI folder in VS Code.
2. Open a terminal in that folder.
3. Create and activate a virtual environment:
      py -m venv venv
      .\venv\Scripts\Activate.ps1
   If PowerShell blocks activation:
      Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
      .\venv\Scripts\Activate.ps1
4. Install dependencies:
      py -m pip install -r requirements.txt
5. Start the server:
      py app.py
6. Open:
      http://127.0.0.1:5050
7. Select “Create an account”. Choose Farmer or Equipment Owner.

HOW TO USE
----------
FARMER
1. Register as Farmer and sign in.
2. Open Find Equipment to search available machines.
3. Use Smart Booking to request an available time slot.
4. Open Nearby Shops, choose the required equipment and search by area.
5. Optionally click Use my GPS, then Search shops to sort coordinate-enabled shops
   by distance.

EQUIPMENT OWNER
1. Register as Equipment Owner and sign in.
2. Open My Listings to add machines, rental/day rate, location and phone.
3. Open My Shop Profile and add shop name, address, equipment types and phone.
4. Add latitude/longitude if you want farmers to see distance from their GPS location.

DATABASE / SECURITY NOTES
-------------------------
• SQLite database farmgrid.db is created automatically on first launch.
• Existing database tables are preserved; the new users/shops tables and equipment
  columns are added automatically.
• Use a unique password of at least 8 characters.
• Before public deployment, set a strong random FARMGRID_SECRET_KEY environment
  variable and use HTTPS. Configure production hosting, backups, CSRF protection,
  rate limiting and a production database before real-world use.
• This is a hackathon/prototype codebase, not a fully audited production service.

OTHER NOTES
-----------
• Weather and map tiles need internet access.
• GPS works only on localhost or HTTPS after permission is granted.
• Voice input works best in Chrome or Edge.
• Workload tests run locally; cloud cost output is illustrative, not an AWS bill.
• lambda_function.py is an optional AWS Lambda sample.
