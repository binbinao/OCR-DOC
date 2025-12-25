#!/usr/bin/env bash

# OCR Translation Project Configuration Checker
# This script validates that the project configuration meets OCR translation requirements

set -e

# Source common functions
SCRIPT_DIR="$(CDPATH="" cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/common.sh"

# Get feature paths
eval $(get_feature_paths)

# Check if we're in an OCR translation project
check_ocr_configuration() {
    echo "🔍 Checking OCR Translation Project Configuration..."
    echo
    
    # Check constitution file for OCR-specific principles
    if [[ -f "$REPO_ROOT/.specify/memory/constitution.md" ]]; then
        echo "📋 Checking constitution file..."
        
        # Check for OCR-specific principles
        if grep -q "OCR Translation Project Constitution" "$REPO_ROOT/.specify/memory/constitution.md"; then
            echo "✅ Constitution file contains OCR project configuration"
        else
            echo "⚠️  Constitution file may not be optimized for OCR projects"
        fi
        
        # Check for specific OCR principles
        local ocr_principles=("Multi-Input Support" "File Management & Archival" "AI Model Flexibility" "Text Position Preservation")
        for principle in "${ocr_principles[@]}"; do
            if grep -q "$principle" "$REPO_ROOT/.specify/memory/constitution.md"; then
                echo "✅ Found principle: $principle"
            else
                echo "❌ Missing principle: $principle"
            fi
        done
    else
        echo "❌ Constitution file not found at $REPO_ROOT/.specify/memory/constitution.md"
    fi
    
    echo
    
    # Check .codebuddy commands for OCR support
    echo "🛠️  Checking .codebuddy command files..."
    
    local codebuddy_files=("speckit.specify.md" "speckit.plan.md" "speckit.tasks.md" "speckit.implement.md")
    
    for file in "${codebuddy_files[@]}"; do
        local file_path="$REPO_ROOT/.codebuddy/commands/$file"
        if [[ -f "$file_path" ]]; then
            if grep -q -i "OCR\|translation\|DeepseekOCR\|LLM" "$file_path"; then
                echo "✅ $file contains OCR-specific guidance"
            else
                echo "⚠️  $file may need OCR-specific optimizations"
            fi
        else
            echo "❌ $file not found"
        fi
    done
    
    echo
    
    # Check .specify templates for OCR support
    echo "📄 Checking .specify template files..."
    
    local template_files=("plan-template.md" "spec-template.md" "tasks-template.md")
    
    for template in "${template_files[@]}"; do
        local template_path="$REPO_ROOT/.specify/templates/$template"
        if [[ -f "$template_path" ]]; then
            if grep -q -i "OCR\|translation\|DeepseekOCR\|LLM" "$template_path"; then
                echo "✅ $template contains OCR-specific patterns"
            else
                echo "⚠️  $template may need OCR-specific patterns"
            fi
        else
            echo "❌ $template not found"
        fi
    done
    
    echo
    
    # Check for required directory structure
    echo "📁 Checking project directory structure..."
    
    local required_dirs=("frontend" "backend" "output/origin" "output/processed")
    
    for dir in "${required_dirs[@]}"; do
        if [[ -d "$REPO_ROOT/$dir" ]]; then
            echo "✅ Directory exists: $dir"
        else
            echo "⚠️  Directory missing: $dir"
        fi
    done
    
    echo
    
    # Check for technology stack indicators
    echo "🔧 Checking technology stack configuration..."
    
    # Check for Flask (Python web framework)
    if [[ -f "$REPO_ROOT/requirements.txt" ]] && grep -q -i "flask" "$REPO_ROOT/requirements.txt"; then
        echo "✅ Flask framework configured"
    elif [[ -f "$REPO_ROOT/pyproject.toml" ]] && grep -q -i "flask" "$REPO_ROOT/pyproject.toml"; then
        echo "✅ Flask framework configured"
    else
        echo "⚠️  Flask framework not detected"
    fi
    
    # Check for OCR library indicators
    if [[ -f "$REPO_ROOT/requirements.txt" ]] && grep -q -i "opencv\|pytesseract\|paddleocr" "$REPO_ROOT/requirements.txt"; then
        echo "✅ OCR libraries configured"
    elif [[ -f "$REPO_ROOT/pyproject.toml" ]] && grep -q -i "opencv\|pytesseract\|paddleocr" "$REPO_ROOT/pyproject.toml"; then
        echo "✅ OCR libraries configured"
    else
        echo "⚠️  OCR libraries not detected (DeepseekOCR may be external)"
    fi
    
    echo
}

# Generate configuration report
generate_ocr_report() {
    echo "📊 OCR Translation Project Configuration Report"
    echo "=============================================="
    echo
    echo "Project Root: $REPO_ROOT"
    echo "Current Branch: $(git branch --show-current 2>/dev/null || echo 'Not a git repository')"
    echo "Date: $(date)"
    echo
    
    check_ocr_configuration
    
    echo "🎯 OCR Configuration Recommendations:"
    echo
    echo "1. Ensure constitution file contains OCR-specific principles"
    echo "2. Verify .codebuddy commands support OCR workflow patterns"
    echo "3. Check .specify templates include OCR-specific user stories"
    echo "4. Confirm directory structure supports multi-input processing"
    echo "5. Validate technology stack includes Flask and OCR libraries"
    echo
    echo "📝 Next Steps:"
    echo "- Run '/speckit.specify' to create OCR project specification"
    echo "- Run '/speckit.plan' to generate OCR-specific implementation plan"
    echo "- Run '/speckit.tasks' to create OCR workflow tasks"
    echo
}

# Main execution
main() {
    case "${1:-}" in
        --help|-h)
            cat << 'EOF'
Usage: check-ocr-config.sh [OPTIONS]

OCR Translation Project Configuration Checker

OPTIONS:
  --help, -h          Show this help message

EXAMPLES:
  # Check OCR project configuration
  ./check-ocr-config.sh

EOF
            exit 0
            ;;
        *)
            generate_ocr_report
            ;;
    esac
}

# Run main function
main "$@"