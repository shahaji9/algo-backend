#!/bin/bash

echo "Running Commands Get Fyers Symbol..."
python3 manage.py fyers_symbolmaster

echo "Running Commands Get AngelOne Symbol..."
python3 manage.py angelone_symbolmaster

echo "Running Commands Get Dhan Symbol..."
python3 manage.py dhan_symbolmaster

echo "File fetched completed."