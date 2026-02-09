# Contributing to kitty-mcp

Thank you for your interest in contributing to kitty-mcp! This document provides guidelines for contributing to this project.

## Development Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/kitty-mcp.git
   cd kitty-mcp
   ```

2. **Install dependencies** with [uv](https://github.com/astral-sh/uv):
   ```bash
   uv sync
   ```

3. **Run tests**:
   ```bash
   uv run pytest
   ```

4. **Run the server**:
   ```bash
   uv run -m kitty_mcp
   ```

## Code Style

This project uses:
- **ruff** for linting and formatting
- **mypy** for type checking
- **pytest** for testing

Run quality checks:
```bash
uv run ruff check src/
uv run ruff format src/
uv run mypy src/
```

## Project Structure

```
kitty-mcp/
├── src/kitty_mcp/          # Main package
│   ├── __init__.py         # Package exports
│   ├── __main__.py         # Entry point
│   ├── server.py           # MCP server and tools
│   ├── kitty.py            # Kitty RC command wrappers
│   ├── state.py            # State management
│   ├── config.py           # Configuration
│   ├── logging.py          # Structured logging
│   └── exceptions.py      # Custom exceptions
├── tests/                  # Test suite
│   ├── unit/               # Unit tests
│   └── integration/        # Integration tests
├── pyproject.toml          # Project configuration
├── README.md               # Project documentation
└── config.json             # Example configuration
```

## Adding New Features

1. **Open an issue** to discuss the feature before implementing
2. **Create a feature branch**: `git checkout -b feature-name`
3. **Implement the feature**:
   - Add type hints everywhere
   - Include comprehensive tests
   - Update documentation
4. **Run tests**: `uv run pytest`
5. **Submit a pull request** with:
   - Clear description of changes
   - Reference to the issue
   - Test results

## MCP Tool Development

When adding new MCP tools:

1. **Tool function** in `src/kitty_mcp/server.py`:
   ```python
   @mcp.tool()
   async def tool_name(param1: str, param2: int = default) -> dict:
       """Tool description for MCP.
       
       Args:
           param1: Description of parameter
           param2: Description of parameter with default
       
       Returns:
           Dictionary with success status and data
       """
       # Implementation
   ```

2. **Kitty wrapper** in `src/kitty_mcp/kitty.py` if needed:
   ```python
   async def kitty_operation(socket_path: str, ...) -> dict:
       """Async kitty RC command wrapper."""
       # Implementation using _run_kitten()
   ```

3. **Error handling** with custom exceptions from `src/kitty_mcp/exceptions.py`:
   ```python
   from kitty_mcp.exceptions import KittyCommandError
   
   # Raise for kitty RC failures
   raise KittyCommandError("Error message", returncode=code)
   ```

4. **Tests** in appropriate test file:
   ```python
   async def test_tool_name():
       # Test implementation
   ```

## Testing

### Unit Tests
Test individual functions and classes:
```bash
uv run pytest tests/unit/
```

### Integration Tests
Test full MCP server functionality:
```bash
uv run pytest tests/integration/
```

### Coverage
Generate coverage report:
```bash
uv run pytest --cov=kitty_mcp --cov-report=html
```

## Submitting Changes

1. **Fork** the repository
2. **Create** a feature branch
3. **Commit** changes with clear messages:
   ```
   type(scope): description
   
   feat(server): add new TUI navigation tool
   fix(config): handle missing state file gracefully
   docs(readme): update installation instructions
   ```
4. **Push** to your fork
5. **Create pull request**:
   - Fill out the PR template
   - Link to relevant issues
   - Ensure CI passes

## Code Review Process

1. **Automated checks** must pass:
   - Linting (ruff)
   - Type checking (mypy)
   - Tests (pytest)
   - Code formatting (ruff format)

2. **Manual review** focuses on:
   - Feature correctness
   - API design
   - Documentation
   - Error handling
   - Performance implications

## Release Process

Releases follow [Semantic Versioning](https://semver.org/):
- **MAJOR**: Breaking changes
- **MINOR**: New features (backwards compatible)
- **PATCH**: Bug fixes (backwards compatible)

Release steps:
1. Update version in `pyproject.toml`
2. Update `CHANGELOG.md`
3. Create Git tag
4. Build and publish to PyPI

## Getting Help

- **Issues**: For bug reports and feature requests
- **Discussions**: For questions and general discussion
- **Documentation**: Check `README.md` and inline docs

## License

By contributing to this project, you agree that your contributions will be licensed under the MIT License.