#!/bin/bash
# repo_summary.sh - Generate a summary report of the repository
# Shows languages, build system signals, entrypoints, and directory structure

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=== Repository Summary Report ===${NC}\n"

# Helper function to check if file exists
print_exists() {
    if [ -f "$1" ]; then
        echo -e "${GREEN}✓${NC} Found: $1"
        # Extract version if possible
        if [[ "$1" == *"package.json"* ]]; then
            if command -v jq &> /dev/null; then
                VERSION=$(jq -r '.version // "unknown"' "$1" 2>/dev/null || echo "unknown")
                echo -e "  ${YELLOW}Version: $VERSION${NC}"
            fi
        elif [[ "$1" == *"pyproject.toml"* ]] || [[ "$1" == *"Cargo.toml"* ]]; then
            VERSION=$(grep -E "^version\s*=" "$1" 2>/dev/null | cut -d'"' -f2 || echo "unknown")
            if [[ "$VERSION" != "unknown" && ! -z "$VERSION" ]]; then
                echo -e "  ${YELLOW}Version: $VERSION${NC}"
            fi
        elif [[ "$1" == *"go.mod"* ]]; then
            VERSION=$(grep -E "^go\s+" "$1" 2>/dev/null | cut -d' ' -f2 || echo "unknown")
            if [[ "$VERSION" != "unknown" && ! -z "$VERSION" ]]; then
                echo -e "  ${YELLOW}Go version: $VERSION${NC}"
            fi
        fi
        return 0
    else
        echo -e "${RED}✗${NC} Not found: $1"
        return 1
    fi
}

echo -e "${BLUE}### Detected Languages (by file extensions)${NC}"
EXTENSIONS=$(find . -type f -name "*.py" -o -name "*.js" -o -name "*.ts" -o -name "*.java" -o -name "*.go" -o -name "*.rs" -o -name "*.rb" -o -name "*.php" -o -name "*.c" -o -name "*.cpp" -o -name "*.h" 2>/dev/null | head -20)

if [ -z "$EXTENSIONS" ]; then
    echo -e "${YELLOW}⚠ No source files detected yet (empty repo)${NC}"
else
    echo "$EXTENSIONS" | sed 's/.*\.//' | sort | uniq -c | sort -rn | while read count lang; do
        if [[ "$lang" == *"py" ]]; then
            echo -e "  ${GREEN}Python${NC}: $count files"
        elif [[ "$lang" == *"js" ]]; then
            echo -e "  ${GREEN}JavaScript${NC}: $count files"
        elif [[ "$lang" == *"ts" ]]; then
            echo -e "  ${GREEN}TypeScript${NC}: $count files"
        elif [[ "$lang" == *"go" ]]; then
            echo -e "  ${GREEN}Go${NC}: $count files"
        elif [[ "$lang" == *"rs" ]]; then
            echo -e "  ${GREEN}Rust${NC}: $count files"
        elif [[ "$lang" == *"java" ]]; then
            echo -e "  ${GREEN}Java${NC}: $count files"
        elif [[ "$lang" == *"rb" ]]; then
            echo -e "  ${GREEN}Ruby${NC}: $count files"
        elif [[ "$lang" == *"c" ]] || [[ "$lang" == *"cpp" ]] || [[ "$lang" == *"h" ]]; then
            echo -e "  ${GREEN}C/C++${NC}: $count files"
        else
            echo -e "  ${GREEN}${lang}${NC}: $count files"
        fi
    done
fi

echo -e "\n${BLUE}### Build System Signals${NC}"
print_exists "package.json" || true
print_exists "pyproject.toml" || true
print_exists "requirements.txt" || true
print_exists "Pipfile" || true
print_exists "Cargo.toml" || true
print_exists "go.mod" || true
print_exists "Makefile" || true
print_exists "CMakeLists.txt" || true
print_exists "pom.xml" || true
print_exists "build.gradle" || true

echo -e "\n${BLUE}### Likely Entrypoints${NC}"
for entrypoint in "main.py" "main.js" "main.ts" "index.js" "index.ts" "app.py" "app.js" "server.py" "main.go" "main.rs" "lib.rs"; do
    if find . -type f -name "$entrypoint" 2>/dev/null | grep -qv ".git"; then
        find . -type f -name "$entrypoint" 2>/dev/null | grep -qv ".git" | while read file; do
            echo -e "  ${GREEN}→${NC} $file"
        done
    fi
done

if ! find . -type f \( -name "main.py" -o -name "main.js" -o -name "main.ts" -o -name "index.js" -o -name "index.ts" -o -name "app.py" -o -name "main.go" -o -name "main.rs" \) 2>/dev/null | grep -qv ".git"; then
    echo -e "${YELLOW}⚠ No standard entrypoints found yet${NC}"
fi

echo -e "\n${BLUE}### Top-Level Directories${NC}"
for dir in $(find . -maxdepth 1 -type d ! -name "." ! -name ".git" ! -name "node_modules" ! -name ".venv" ! -name "venv" ! -name "env" ! -name "__pycache__" ! -name "target" ! -name "dist" ! -name "build" -print 2>/dev/null | sort); do
    DIR_NAME=$(basename "$dir")
    FILE_COUNT=$(find "$dir" -type f 2>/dev/null | wc -l)
    if [ "$FILE_COUNT" -eq 0 ]; then
        echo -e "  ${YELLOW}$DIR_NAME/${NC} (empty)"
    else
        echo -e "  ${GREEN}$DIR_NAME/${NC} ($FILE_COUNT files)"
    fi
done

# If no directories found
if ! find . -maxdepth 1 -type d ! -name "." ! -name ".git" ! -name "node_modules" -print 2>/dev/null | grep -q .; then
    echo -e "${YELLOW}⚠ No subdirectories found${NC}"
fi

echo -e "\n${BLUE}### Configuration Files${NC}"
print_exists ".env" || true
print_exists ".env.example" || true
print_exists "config.json" || true
print_exists "config.yaml" || true
print_exists "config.yml" || true
print_exists ".gitignore" || true
print_exists "Dockerfile" || true
print_exists "docker-compose.yml" || true

echo -e "\n${BLUE}=== End of Summary ===${NC}"