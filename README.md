# StyleHub – Clothing Online Store

A beginner-friendly Flask clothing store with login, registration, product browsing, cart and demo checkout.

## Folder structure

```text
StyleHub/
├── app.py
├── requirements.txt
├── README.md
├── templates/
│   ├── index.html
│   └── auth.html
└── static/
    ├── style.css
    └── app.js
```

## Run locally (Windows)

1. Extract the ZIP file.
2. Open Command Prompt in the `StyleHub` folder.
3. Install dependencies:

   ```cmd
   pip install -r requirements.txt
   ```

4. Start the app:

   ```cmd
   python app.py
   ```

5. Open http://127.0.0.1:5000
6. Choose **Register** to create an account, then log in and shop.

The local starter version stores users and orders in SQLite (`stylehub.db`). Passwords are stored as secure password hashes, not plain text. This version is not yet connected to DynamoDB or SNS. For AWS deployment, set a strong `STYLEHUB_SECRET_KEY`, use an EC2 IAM role, and migrate user/order storage to DynamoDB before treating it as production-ready. Use HTTPS and add CSRF protection before a public production launch.
