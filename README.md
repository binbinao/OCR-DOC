# OCR-DOC: Image Chinese to English Translation

A Flask-based web application for translating Chinese text in images to English.

## Features

- 📤 **Multi-Input Support**: Upload images, capture webpage screenshots, or upload PDF documents
- 🔍 **OCR Recognition**: Chinese text detection and recognition using DeepSeek OCR
- 🔄 **AI Translation**: Multi-AI LLM model support with configurable fallback (DeepSeek, OpenAI, Anthropic)
- 📍 **Position Preservation**: Translated English text placed at original Chinese text positions
- 📁 **File Management**: Automatic archival with timestamp-based naming

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment file and fill in your API keys:

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:
- `DEEPSEEK_API_KEY` - DeepSeek API key (primary)
- `OPENAI_API_KEY` - OpenAI API key (optional)
- `ANTHROPIC_API_KEY` - Anthropic API key (optional)

### 3. Run the Application

```bash
python run.py
```

The application will be available at `http://localhost:5000`

## Project Structure

```
OCR-DOC/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── config.py            # Configuration management
│   ├── routes/
│   │   ├── main.py          # Main page routes
│   │   ├── upload.py        # File upload routes
│   │   └── api.py           # API endpoints
│   ├── services/            # Business logic (OCR, Translation)
│   └── templates/
│       └── index.html       # Frontend UI
├── output/
│   ├── origin/              # Archived original files
│   ├── processed/           # Translated results
│   └── temp/                # Temporary files
├── .env.example             # Environment template
├── requirements.txt         # Python dependencies
└── run.py                   # Application entry point
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main web interface |
| `/health` | GET | Health check |
| `/upload/image` | POST | Upload image file |
| `/upload/document` | POST | Upload PDF document |
| `/api/models` | GET | List available AI models |
| `/api/files` | GET | List uploaded files |
| `/ocr/recognize/<file_id>` | POST | OCR recognize text |
| `/translate/image/<file_id>` | POST | Translate image text |
| `/translate/text` | POST | Translate single text |
| `/render/image/<file_id>` | POST | Render translated image |
| `/render/download/<filename>` | GET | Download rendered image |
| `/screenshot/capture` | POST | Capture webpage screenshot |
| `/pdf/upload` | POST | Upload and convert PDF |
| `/pdf/info` | POST | Get PDF information |

## Development Milestones

- [x] **M1**: Project infrastructure (Flask, config, routes)
- [x] **M2**: Image upload & archival
- [x] **M3**: OCR integration (DeepSeek)
- [x] **M4**: AI translation (Multi-LLM)
- [x] **M5**: Text replacement in images
- [x] **M6**: Extended input support (webpage, PDF)

## Extended Features

### Web Screenshot
Capture screenshots from any URL using Playwright:
```bash
# Install Playwright browser
pip install playwright
playwright install chromium
```

### PDF Processing
Convert PDF documents to images for OCR:
- Uses PyMuPDF for high-quality conversion
- Supports multi-page PDFs
- Configurable DPI and output format

## License

MIT License