import redis
import json
import random

r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# Function to generate a random order ID
def generate_random_order_id():
    return random.randint(1000000000, 9999999999)

# Function to save Dhan order IDs
def save_dhan_order_ids(dhan_id):
    order_id = generate_random_order_id()  # Generate a random order ID
    existing_data = r.get(dhan_id)
    if existing_data:
        order_dict = json.loads(existing_data)
    else:
        order_dict = {}
    
    if 'Dhan' not in order_dict:
        order_dict['Dhan'] = []
    
    order_dict['Dhan'].append(order_id)  # Append new random order ID
    r.set(dhan_id, json.dumps(order_dict))

# Function to save Fyers order IDs
def save_fyers_order_ids(dhan_id):
    order_id = generate_random_order_id()  # Generate a random order ID
    existing_data = r.get(dhan_id)
    if existing_data:
        order_dict = json.loads(existing_data)
    else:
        order_dict = {}
    
    if 'Fyers' not in order_dict:
        order_dict['Fyers'] = []
    
    order_dict['Fyers'].append(order_id)  # Append new random order ID
    r.set(dhan_id, json.dumps(order_dict))

# Function to save Angelone order IDs
def save_angelone_order_ids(dhan_id):
    order_id = generate_random_order_id()  # Generate a random order ID
    existing_data = r.get(dhan_id)
    if existing_data:
        order_dict = json.loads(existing_data)
    else:
        order_dict = {}
    
    if 'Angelone' not in order_dict:
        order_dict['Angelone'] = []
    
    order_dict['Angelone'].append(order_id)  # Append new random order ID
    r.set(dhan_id, json.dumps(order_dict))

# The ID of the Dhan account for which orders are saved
dhan_id = '45456456456456465'

# Call the functions to save random order IDs for each broker
save_angelone_order_ids(dhan_id)
save_fyers_order_ids(dhan_id)
save_dhan_order_ids(dhan_id)

# Retrieve the saved data and print it
saved_data = r.get(dhan_id)
print(json.dumps(json.loads(saved_data), indent=4))

