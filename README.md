# Text-Based Minesweeper for LLMs

A client-server minesweeper game designed for LLMs to play autonomously, with a CLI client for human debugging.

## Features

- **Server**: Standard 9x9 minesweeper with 10 mines, flood-fill mechanics
- **CLI Client**: Human-playable interface with coordinate-based commands
- **LLM Client**: Autonomous LLM player using litellm library

## Board Representation

The board is displayed in grid format with coordinates:

```
   0   1   2
0  .   .   .
1  .   1   .
2  .   .   .
```

## Symbols

- . = Unrevealed cell
- F = Flagged cell
- # = Revealed empty cell (0 adjacent mines)
- 1-8 = Revealed numbered cells
- * = Mine (shown when game ends)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### 1. Start the Server

```bash
python server.py
```

### 2. Play with CLI Client (Human)

```bash
python cli_client.py
```

Commands:
- `open <row>,<col>` - Open a cell (e.g., `open 1,2`)
- `flag <row>,<col>` - Flag a cell (e.g., `flag 3,4`)
- `unflag <row>,<col>` - Unflag a cell (e.g., `unflag 3,4`)
- `board` - Show current board
- `new` - Start new game
- `quit` - Exit

### 3. Watch LLM Play

**With real LLM (requires litellm and API keys):**
```bash
python llm_client.py gpt-3.5-turbo
```

Or with other models:
```bash
python llm_client.py claude-3-sonnet-20240229
python llm_client.py gpt-4
```

The LLM client includes robust error handling:
- **API failures**: 3 retry attempts with 10-second delays
- **Invalid moves**: Automatic correction requests with feedback
- **Server rejections**: Alternative move requests with context
- **Intelligent classification**: Temporary vs configuration issues
- **Graceful recovery**: No fatal errors for recoverable mistakes

**With mock LLM (for testing without API keys):**
```bash
python mock_llm_client.py gpt-4-simulation
```

## Architecture

- **server.py**: Game logic, mine placement, flood-fill, client handling
- **cli_client.py**: Human interface with command parsing
- **llm_client.py**: Autonomous LLM player with litellm integration and retry logic
- **mock_llm_client.py**: Mock LLM player for testing without API keys

## Features

- **Conversational gameplay**: LLMs provide reasoning for each move
- **Dual display formats**: Compact ASCII grid + detailed coordinates
- **Robust error handling**: API retries + invalid move recovery with feedback
- **Complete flag management**: Flag, unflag, and toggle operations
- **Clean ASCII symbols**: Terminal-friendly display (no Unicode issues)
- **Multi-client support**: Server handles concurrent games

The server handles multiple concurrent clients and maintains separate game states for each connection.