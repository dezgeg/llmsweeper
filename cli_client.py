#!/usr/bin/env python3
"""
CLI Minesweeper Client
Allows humans to play minesweeper through command line interface
"""

import socket
import json
import sys

class MinesweeperCLIClient:
    def __init__(self, host='localhost', port=8888):
        self.host = host
        self.port = port
        self.sock = None
    
    def connect(self):
        """Connect to the minesweeper server"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            print(f"Connected to minesweeper server at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"Failed to connect: {e}")
            return False
    
    def send_request(self, request):
        """Send request to server and get response"""
        try:
            self.sock.send(json.dumps(request).encode('utf-8'))
            response = self.sock.recv(4096).decode('utf-8')
            return json.loads(response)
        except Exception as e:
            print(f"Communication error: {e}")
            return None
    
    def display_board(self, board):
        """Display the board in grid format with coordinates"""
        print("\n   ", end="")
        for c in range(len(board[0])):
            print(f" {c} ", end="")
        print()
        
        for r in range(len(board)):
            print(f"{r}  ", end="")
            for c in range(len(board[r])):
                print(f" {board[r][c]} ", end="")
            print()
        print()
    
    def parse_coordinates(self, coord_str):
        """Parse coordinate string like '1,2' into (row, col)"""
        try:
            parts = coord_str.strip().split(',')
            if len(parts) != 2:
                return None
            row, col = int(parts[0]), int(parts[1])
            return row, col
        except ValueError:
            return None
    
    def play(self):
        """Main game loop"""
        if not self.connect():
            return
        
        print("Welcome to Minesweeper!")
        print("Commands:")
        print("  open <row>,<col>   - Open a cell (e.g., 'open 1,2')")
        print("  flag <row>,<col>   - Flag a cell (e.g., 'flag 3,4')")
        print("  unflag <row>,<col> - Unflag a cell (e.g., 'unflag 3,4')")
        print("  board             - Show current board")
        print("  new               - Start new game")
        print("  quit              - Exit game")
        print()
        
        # Get initial board
        response = self.send_request({"action": "get_board"})
        if response:
            self.display_board(response["board"])
        
        try:
            while True:
                command = input("Enter command: ").strip().lower()
                
                if command == "quit":
                    break
                elif command == "board":
                    response = self.send_request({"action": "get_board"})
                    if response:
                        self.display_board(response["board"])
                        if response.get("game_over"):
                            if response.get("won"):
                                print("*** Congratulations! You won! ***")
                            else:
                                print("*** Game Over! You hit a mine! ***")
                elif command == "new":
                    response = self.send_request({"action": "new_game"})
                    if response:
                        print("New game started!")
                        self.display_board(response["board"])
                elif command.startswith("open "):
                    coord_str = command[5:]
                    coords = self.parse_coordinates(coord_str)
                    if coords:
                        row, col = coords
                        response = self.send_request({"action": "open", "row": row, "col": col})
                        if response:
                            if response.get("success"):
                                self.display_board(response["board"])
                                if response.get("game_over"):
                                    if response.get("won"):
                                        print("*** Congratulations! You won! ***")
                                    else:
                                        print("*** Game Over! You hit a mine! ***")
                            else:
                                print(f"Error: {response.get('message', 'Invalid move')}")
                        else:
                            print("Failed to communicate with server")
                    else:
                        print("Invalid coordinates. Use format: open <row>,<col>")
                elif command.startswith("flag "):
                    coord_str = command[5:]
                    coords = self.parse_coordinates(coord_str)
                    if coords:
                        row, col = coords
                        response = self.send_request({"action": "flag", "row": row, "col": col})
                        if response:
                            if response.get("success"):
                                self.display_board(response["board"])
                            else:
                                print(f"Error: {response.get('message', 'Invalid move')}")
                        else:
                            print("Failed to communicate with server")
                    else:
                        print("Invalid coordinates. Use format: flag <row>,<col>")
                elif command.startswith("unflag "):
                    coord_str = command[7:]
                    coords = self.parse_coordinates(coord_str)
                    if coords:
                        row, col = coords
                        response = self.send_request({"action": "unflag", "row": row, "col": col})
                        if response:
                            if response.get("success"):
                                self.display_board(response["board"])
                                if response.get("message"):
                                    print(response["message"])
                            else:
                                print(f"Error: {response.get('message', 'Invalid move')}")
                        else:
                            print("Failed to communicate with server")
                    else:
                        print("Invalid coordinates. Use format: unflag <row>,<col>")
                else:
                    print("Unknown command. Type 'quit' to exit.")
        
        except KeyboardInterrupt:
            print("\nGoodbye!")
        finally:
            if self.sock:
                self.sock.close()

if __name__ == "__main__":
    client = MinesweeperCLIClient()
    client.play()