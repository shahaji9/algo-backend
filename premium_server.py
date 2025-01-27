import asyncio
import websockets
import json

async def websocket_handler(websocket):
    try:
        # while True:
            # This will continuously listen for messages sent from the client
            async for message in websocket:
                client_ip = websocket.remote_address[0]
                print(f"Received message from client {client_ip}")

                # Decode the incoming message (JSON)
                data = json.loads(message)
                print("Received data from client:", data)

                # Process the data, and send a response back to the client
                response_data = {"status": "success", "message": "Data processed successfully"}

                # Send data back to the client
                await websocket.send(json.dumps(data))

    except Exception as e:
        print(f"Error: {e}")
    finally:
        # Close the connection when finished
        await websocket.close()

# Start the WebSocket server
async def start_server():
    server = await websockets.serve(websocket_handler, '0.0.0.0', 6789)  # Listen on all interfaces
    print("WebSocket Server started on ws://0.0.0.0:6789")
    await server.wait_closed()

# Running the WebSocket server
if __name__ == "__main__":
    asyncio.run(start_server())
