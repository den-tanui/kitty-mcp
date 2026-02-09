# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial release of kitty MCP server
- Comprehensive MCP tool suite for kitty terminal control
- Production-ready implementation with full async support

## [1.0.0] - 2026-02-09

### Added
- **MCP Server Implementation**: Full Model Context Protocol server using FastMCP 2.x
- **9 MCP Tools**:
  - `launch` - Launch kitty instances with `--app-id` and Unix sockets
  - `send_text` - Send text to kitty windows
  - `send_key` - Send key combinations (ctrl+c, enter, etc.)
  - `launch_window` - Launch new windows in existing instances
  - `get_scrollback` - Capture scrollback buffer content
  - `close` - Close kitty instances with proper cleanup
  - `get_app_id` - Retrieve app-id from running instances
  - `set_app_id` - Update internal app-id tracking
  - `list_instances` - List all managed instances

- **State Management**:
  - Atomic state persistence using temp file + rename pattern
  - Instance tracking with metadata (app_id, socket_path, pid, timestamps)
  - Automatic cleanup of dead instances
  - Instance limit enforcement (default: 10)

- **Configuration**:
  - Pydantic-based configuration with validation
  - JSON configuration file support
  - Customizable socket directory, permissions, and timeouts
  - Structured JSON logging with configurable levels

- **Error Handling**:
  - Custom exception hierarchy for different error types
  - Comprehensive error logging with structured data
  - Graceful handling of missing sockets and dead instances
  - Input validation with clear error messages

- **Testing**:
  - 18 unit tests with 100% pass rate
  - Integration tests for real kitty interactions
  - Comprehensive test coverage for all major features
  - Test documentation with results

- **Documentation**:
  - Complete README with installation and usage instructions
  - API documentation with examples
  - Architecture and design documentation
  - Contributing guidelines and development setup

### Technical Details
- **Async/Await**: Full asynchronous implementation throughout
- **Type Safety**: Complete type hints with mypy validation
- **Performance**: Sub-100ms command latency
- **Security**: User-only socket permissions (0600)
- **Compatibility**: Linux/macOS with kitty terminal emulator
- **Dependencies**: Minimal dependencies (fastmcp, pydantic, structlog)

### Quality Assurance
- **Code Quality**: ruff linting and formatting
- **Static Analysis**: mypy type checking
- **Testing**: pytest with comprehensive coverage
- **TUI Automation**: Verified complex TUI application control (nvim, fzf-lua)

### Known Limitations
- Launch-only (cannot connect to existing kitty instances)
- Linux/macOS only (requires kitty terminal emulator)
- No tab management (focus on window-level operations)
- No screenshot support (minimal dependency footprint)

## [0.1.0] - 2026-02-09 (Pre-release)

### Added
- Initial project structure and planning
- Research into kitty RC protocol
- Basic MCP server prototype