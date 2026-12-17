# SpaceRent – Space Rental Customer Portal

A beginner-friendly Streamlit + SQLite prototype for a space rental business. It includes customer registration/sign-in, space browsing, availability checking, reservations, package pricing, booking summaries, payment information/proof upload, reservation history, cancellation, and booking status tracking.

## Run locally
1. Install Python 3.10 or newer.
2. Download or clone this repository.
3. Open a terminal in the project folder.
4. Run:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```
5. Open the local URL shown in the terminal (usually http://localhost:8501).

## Deploy with GitHub and Streamlit Community Cloud
1. Create a new GitHub repository, for example `space-rental-management`.
2. Upload `app.py`, `requirements.txt`, `README.md`, and `.gitignore`.
3. Go to https://share.streamlit.io/ and sign in with GitHub.
4. Choose **New app**, select your repository and branch, and set the main file path to `app.py`.
5. Deploy. Streamlit will install packages from `requirements.txt`.

## Demo account
Create your own customer account from the app's **Create account** tab. There is no hard-coded demo password.

## Important prototype notes
- The app creates `space_rental.db` automatically and inserts four sample spaces.
- The sample space photos are remote Unsplash image URLs; an internet connection is needed to display them.
- This is a customer-side prototype. It does not yet include an administrator dashboard for approving/rejecting bookings, managing spaces, or verifying payments.
- SQLite and local uploaded files are suitable for a prototype, but a deployed app may use an ephemeral filesystem. For a production deployment, use a hosted database and persistent file storage.
- Payment submission only records a payment method and optional proof file. It does not charge a card or transfer money.
- Change sample space names, prices, photos, capacities, amenities, and policies to match your actual business.
