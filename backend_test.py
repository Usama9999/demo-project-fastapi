# import pytest
# import requests
# import json
# import os
# from config.database import provider_coll
# import stripe

# stripe.api_key = os.environ.get("STRIPE_KEY")

# base_url = "https://api.noteszen.com/v1"
# success_access_token = None
# empty_access_token = None

# basic_access_token = None
# premium_access_token = None
# ultimate_access_token = None

# basic_user = {
#     "first_name": "Test Basic",
#     "last_name": 'User',
#     "password": "12345678",
#     "email": "basic@zynthe.com",
#     "type": "email",
#     "verified": True,
#     "uId": "basiceg6JZYWv1fuyvW3t3QbkRl1"
# }
# premium_user = {
#     "first_name": "Test Premium",
#     "email": "premium@zynthe.com",
#     "type": "google",
#     "verified": True,
#     "last_name": 'User',
#     "uId": "Premiumeg6JZYWv1fuyvW3t3QbkRl1",
#     "password": ""
# }


# # Setup test users


# def test_setup_module():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token

#     # Add basic user if it doesn't exist
#     provider_coll.delete_one({"email": "basic@zynthe.com"})

#     # Add premium user if it doesn't exist
#     provider_coll.delete_one({"email": premium_user['email']})


# # def test_buy_plan():
# #     global base_url
# #     global basic_user
# #     global premium_user
# #     global basic_access_token
# #     global premium_access_token
# #     global ultimate_access_token

# #     # Add basic user if it doesn't exist
# #     customer_list = stripe.Customer.list(email=premium_user['email'])
# #     if customer_list and len(customer_list.data) > 0:
# #         customer = customer_list.data[0]
# #     else:
# #         customer = stripe.Customer.create(
# #             email=premium_user['email'])

# #     assert customer is not None
# #     subscriptions = stripe.Subscription.list(customer=customer.id)

# #     # Check if the customer has any active subscriptions
# #     has_active_subscription = any(
# #         subscription.status == "active" for subscription in subscriptions.data)
# #     if not has_active_subscription:
# #         prices = stripe.Price.list(product=PREMIUM_PLAN)

# #         assert len(prices.data) > 1, f"Message : No price found"
# #         # selected_price = prices.data[1]
# #         subscription = stripe.Subscription.create(
# #             customer=customer.id,
# #             items=[
# #                 {
# #                     "price": "price_1NpdtZAzXDAaFJyB0zK4xPkr",
# #                 }
# #             ],
# #         )
# #         assert subscription.id is not None


# def test_signup():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "provider/auth"

#     # Basic tier
#     payload = basic_user
#     response = requests.post(f"{base_url}/{endpoint}", json=payload)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"
#     provider_coll.update_one({'email': basic_user['email']}, {
#                              "$set": {'verified': True}}, upsert=True)
#     # Premium tier
#     payload = premium_user
#     response = requests.post(f"{base_url}/{endpoint}", json=payload)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"

#     assert "token" in response.json()['result']
#     premium_access_token = response.json()['result']['token']

#     # Data type validation
#     payload = basic_user
#     payload['uId'] = 123
#     response = requests.post(f"{base_url}/{endpoint}", json=payload)
#     assert response.json()[
#         'status'] == "fail", f"Message : {response.json()['message']}"


# def test_verifyOtp():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "provider/verify_otp"

#     # Basic tier
#     provider_coll.update_one({'email': basic_user['email']}, {
#                              "$set": {'verified': True}}, upsert=True)
#     payload = {'email': basic_user['email'], 'otp': 12334}
#     response = requests.post(f"{base_url}/{endpoint}", json=payload)
#     assert response.json()[
#         'status'] == "fail", f"Message : {response.json()['message']}"


# def test_login():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "provider/login"

#     # Basic tier
#     payload = basic_user
#     response = requests.post(f"{base_url}/{endpoint}", json=payload)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"
#     assert "token" in response.json()['result']
#     basic_access_token = response.json()['result']['token']


# def test_statusDone():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "provider/serveyDone"

#     # Basic tier
#     payload = {}
#     headers = {'Authorization': f'Bearer {basic_access_token}'}
#     response = requests.put(f"{base_url}/{endpoint}",
#                             json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"

#     # Premium tier
#     payload = {}
#     headers = {'Authorization': f'Bearer {premium_access_token}'}
#     response = requests.post(
#         f"{base_url}/{endpoint}", json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"


# def test_update():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "provider/"

#     # Basic tier
#     payload = {"first_name": "Test Premium",
#                "last_name": 'User Updated',
#                "password": ""}
#     headers = {'Authorization': f'Bearer {premium_access_token}'}
#     response = requests.put(f"{base_url}/{endpoint}",
#                             json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"


# def test_add_template():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "template/"

#     payload = {
#         "type": "sick-visit",
#         "title": "Test",
#         "physician_note": "",
#         "text": "Testing text"
#     }
#     headers = {'Authorization': f'Bearer {basic_access_token}'}
#     response = requests.post(f"{base_url}/{endpoint}",
#                              json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"


# def test_get_template():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "template/"

#     payload = {
#         "type": "sick-visit",
#         "title": "Test",
#         "physician_note": "",
#         "text": "Testing text"
#     }
#     headers = {'Authorization': f'Bearer {basic_access_token}'}
#     response = requests.get(f"{base_url}/{endpoint}",
#                             json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"


# def test_delete_template():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "template/65"

#     payload = {}
#     headers = {'Authorization': f'Bearer {basic_access_token}'}
#     response = requests.delete(f"{base_url}/{endpoint}",
#                                json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "fail", f"Message : {response.json()['message']}"


# def test_add_encounter():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "encounter/"

#     payload = {
#         "patient": {
#             "first_name": "Ahmad",
#             "last_name": "Shahbaz",
#             "dob": "2023-02-02T00:00:00"
#         },
#         "entry_date": "2023-02-02T00:00:00",
#         "note": "124",
#         "transcription": "123",
#         "physician_notes": "123",
#         "template_id": "6535607edaababf6d2190abb"
#     }

#     headers = {'Authorization': f'Bearer {basic_access_token}'}
#     response = requests.post(f"{base_url}/{endpoint}",
#                              json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"


# def test_add_encounter():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "encounter/"

#     payload = {
#         "patient": {
#             "first_name": "Ahmad",
#             "last_name": "Shahbaz",
#             "dob": "2023-02-02T00:00:00"
#         },
#         "entry_date": "2023-02-02T00:00:00",
#         "note": "124",
#         "transcription": "123",
#         "template_id": "6535607edaababf6d2190abb"
#     }

#     headers = {'Authorization': f'Bearer {basic_access_token}'}
#     response = requests.post(f"{base_url}/{endpoint}",
#                              json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "fail", f"Message : {response.json()['message']}"


# def test_get_encounter():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "encounter/?scheduled=True"

#     payload = {}

#     headers = {'Authorization': f'Bearer {basic_access_token}'}
#     response = requests.post(f"{base_url}/{endpoint}",
#                              json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"


# def test_get_patient():
#     global base_url
#     global basic_user
#     global premium_user
#     global basic_access_token
#     global premium_access_token
#     global ultimate_access_token
#     endpoint = "patient/?search=Ahmad"

#     payload = {}

#     headers = {'Authorization': f'Bearer {basic_access_token}'}
#     response = requests.post(f"{base_url}/{endpoint}",
#                              json=payload, headers=headers)
#     assert response.json()[
#         'status'] == "success", f"Message : {response.json()['message']}"
