"""PDF extraction service for document processing.

This service extracts text and data from PDF documents using PyMuPDF (fitz).
It detects document types, extracts relevant fields using regex patterns,
calculates confidence scores, and detects duplicate documents.
"""
import re
import hashlib
import base64
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except ImportError:
    PYMUPDF_AVAILABLE = False


class ExtractionStatus(Enum):
    """Status of PDF extraction process."""
    SUCCESS = 'success'
    PARTIAL = 'partial'
    FAILED = 'failed'
    NO_TEXT = 'no_text'  # Scanned document without OCR
    INVALID_PDF = 'invalid_pdf'


@dataclass
class ExtractionResult:
    """Result of PDF extraction process."""
    status: ExtractionStatus
    document_type: Optional[str] = None
    extracted_data: Dict[str, Any] = field(default_factory=dict)
    confidence_score: float = 0.0
    raw_text: str = ''
    file_hash: str = ''
    page_count: int = 0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class PDFExtractionService:
    """Service for extracting data from PDF documents.

    Supports:
    - Mexican passports
    - Bank statements
    - Employment letters
    - Visa application forms

    Features:
    - Document type detection
    - Field extraction with regex patterns
    - Confidence score calculation
    - Duplicate detection via SHA-256 hash
    - Scanned document detection
    """

    # Document type detection patterns
    DOCUMENT_TYPE_PATTERNS = {
        'visa_form': [
            r'SOLICITUD DE VISA',
            r'FORMULARIO DE SOLICITUD',
            r'VISA APPLICATION',
            r'DS-160',
            r'FORMULARIO',
            r'Immigration',
            r'Consular',
            r'Tipo de Visa',
            r'Pais de Destino',
            r'Categoria de Visa',
        ],
        'passport': [
            r'PASAPORTE',
            r'PASSPORT',
            r'ESTADOS UNIDOS MEXICANOS',
            r'P<MEX',
            r'Fecha de Caducidad',
            r'Date of Birth',
            r'Nacionalidad',
        ],
        'bank_statement': [
            r'Estado de Cuenta',
            r'Account Statement',
            r'Saldo',
            r'Balance',
            r'CLABE',
            r'Numero de Cuenta',
            r'Account Number',
            r'Deposito',
            r'Retiro',
        ],
        'employment_letter': [
            r'CARTA LABORAL',
            r'CONSTANCIA DE TRABAJO',
            r'A QUIEN CORRESPONDA',
            r'hacemos constar',
            r'empleado de',
            r'Salario',
            r'Recursos Humanos',
            r'cargo de',
        ],
    }

    # Field extraction patterns per document type
    EXTRACTION_PATTERNS = {
        'passport': {
            'full_name': [
                r'Apellidos?\s*/?\s*Surname[s]?:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
                r'Nombre[s]?\s*/?\s*Given Name[s]?:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
            ],
            'surname': [
                r'Apellidos?\s*/?\s*Surname[s]?:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
            ],
            'given_names': [
                r'Nombre[s]?\s*/?\s*Given Name[s]?:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
            ],
            'passport_number': [
                r'Pasaporte\s*No\.?\s*/?\s*Passport\s*No\.?:?\s*([A-Z0-9]+)',
                r'No\.\s*de\s*Pasaporte:?\s*([A-Z0-9]+)',
                r'([A-Z]\d{8})',  # Mexican passport format: Letter + 8 digits
            ],
            'nationality': [
                r'Nacionalidad\s*/?\s*Nationality:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s/]+)',
            ],
            'date_of_birth': [
                r'Fecha\s*de\s*Nacimiento\s*/?\s*Date\s*of\s*Birth:?\s*\n?\s*(\d{2}/[A-Z]{3}/\d{4})',
                r'Nacimiento:?\s*(\d{2}[-/]\d{2}[-/]\d{4})',
                r'(\d{2}/[A-Z]{3}/\d{4})',
            ],
            'expiration_date': [
                r'Fecha\s*de\s*Caducidad\s*/?\s*Expiration\s*Date:?\s*\n?\s*(\d{2}/[A-Z]{3}/\d{4})',
                r'Caducidad:?\s*(\d{2}[-/]\d{2}[-/]\d{4})',
                r'Vigencia:?\s*(\d{2}[-/]\d{2}[-/]\d{4})',
            ],
            'issue_date': [
                r'Fecha\s*de\s*Expedicion\s*/?\s*Date\s*of\s*Issue:?\s*\n?\s*(\d{2}/[A-Z]{3}/\d{4})',
            ],
            'place_of_birth': [
                r'Lugar\s*de\s*Nacimiento\s*/?\s*Place\s*of\s*Birth:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s,]+)',
            ],
            'sex': [
                r'Sexo\s*/?\s*Sex:?\s*([MF])',
            ],
        },
        'bank_statement': {
            'account_holder': [
                r'Titular\s*de\s*la\s*Cuenta:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
                r'Nombre\s*del\s*Cliente:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
            ],
            'account_number': [
                r'Numero\s*de\s*Cuenta:?\s*\n?\s*([\d\-]+)',
                r'Account\s*Number:?\s*([\d\-]+)',
            ],
            'clabe': [
                r'CLABE:?\s*(\d{18})',
            ],
            'bank_name': [
                r'(BANCO\s+[A-ZÑÁÉÍÓÚ\s]+(?:S\.?A\.?\s*(?:DE\s*C\.?V\.?)?)?)',
                r'(BBVA|SANTANDER|BANAMEX|BANORTE|HSBC|SCOTIABANK)',
            ],
            'statement_period': [
                r'Periodo[:\s]+(\d{2}/\w+/\d{4})\s*[-–]\s*(\d{2}/\w+/\d{4})',
                r'Del\s+(\d{2}/\d{2}/\d{4})\s+al\s+(\d{2}/\d{2}/\d{4})',
            ],
            'initial_balance': [
                r'Saldo\s*Inicial:?\s*\$?([\d,]+\.?\d*)',
                r'Initial\s*Balance:?\s*\$?([\d,]+\.?\d*)',
            ],
            'final_balance': [
                r'Saldo\s*Final:?\s*\$?([\d,]+\.?\d*)',
                r'Final\s*Balance:?\s*\$?([\d,]+\.?\d*)',
                r'Saldo\s*Actual:?\s*\$?([\d,]+\.?\d*)',
            ],
            'currency': [
                r'(MXN|USD|EUR)',
                r'Moneda:?\s*([A-Z]{3})',
            ],
        },
        'employment_letter': {
            'employee_name': [
                r'(?:constar\s+que|certifica\s+que):?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
                r'empleado\s+([A-ZÑÁÉÍÓÚ\s]+)\s+(?:labora|trabaja)',
            ],
            'company_name': [
                r'([A-ZÑÁÉÍÓÚ\s]+(?:S\.?A\.?\s*(?:DE\s*C\.?V\.?)?|S\.?C\.?))',
                r'empresa\s+([A-ZÑÁÉÍÓÚ\s]+)',
            ],
            'position': [
                r'cargo\s*(?:de)?:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
                r'puesto\s*(?:de)?:?\s*\n?\s*([A-ZÑÁÉÍÓÚ\s]+)',
                r'(?:desempena|desempenando)\s+(?:el\s+cargo\s+de\s+)?([A-ZÑÁÉÍÓÚ\s]+)',
            ],
            'start_date': [
                r'desde\s+(?:el\s+)?(\d{2}\s*(?:de\s+)?[A-Za-zñáéíóú]+\s*(?:de\s+)?\d{4})',
                r'fecha\s*de\s*ingreso:?\s*(\d{2}/\d{2}/\d{4})',
            ],
            'salary': [
                r'Salario\s*(?:Mensual\s*)?(?:Bruto)?:?\s*\$?([\d,]+\.?\d*)',
                r'sueldo\s*(?:mensual)?:?\s*\$?([\d,]+\.?\d*)',
                r'percibe\s*\$?([\d,]+\.?\d*)',
            ],
            'contract_type': [
                r'(?:Tipo\s*de\s*)?Contrato:?\s*([A-Za-zñáéíóú\s]+)',
                r'contrato\s+(indefinido|temporal|por\s+obra)',
            ],
            'employee_id': [
                r'(?:Numero\s*de\s*)?Empleado:?\s*([\w\-]+)',
                r'No\.\s*Empleado:?\s*([\w\-]+)',
            ],
            'department': [
                r'Departamento:?\s*([A-Za-zñáéíóú\s]+)',
                r'Area:?\s*([A-Za-zñáéíóú\s]+)',
            ],
        },
        'visa_form': {
            'full_name': [
                r'Nombre\s*Completo:?\s*\n?\s*([A-ZÑÁÉÍÓÚA-zñáéíóú\s]+?)(?:\n|$)',
                r'(?:Nombre\s*del\s*)?Solicitante:?\s*([A-ZÑÁÉÍÓÚ\s]+)',
                r'Applicant\s*Name:?\s*([A-ZÑÁÉÍÓÚ\s]+)',
            ],
            'date_of_birth': [
                r'Fecha\s*de\s*Nacimiento:?\s*\n?\s*(\d{2}/\d{2}/\d{4})',
                r'Nacimiento:?\s*(\d{2}[-/]\d{2}[-/]\d{4})',
            ],
            'nationality': [
                r'Nacionalidad:?\s*\n?\s*([A-ZÑÁÉÍÓÚA-zñáéíóú\s]+?)(?:\n|$)',
            ],
            'email': [
                r'Email:?\s*\n?\s*([\w.+-]+@[\w-]+\.[\w.]+)',
                r'Correo:?\s*\n?\s*([\w.+-]+@[\w-]+\.[\w.]+)',
            ],
            'phone': [
                r'[Tt]ele?fono:?\s*\n?\s*(\+?[\d\s\-\(\)]+)',
            ],
            'address': [
                r'[Dd]irecci[oó]n:?\s*\n?\s*(.+?)(?:\n\n|\nDATOS|\nINFORMACION)',
            ],
            'visa_type': [
                r'Tipo\s*de\s*Visa:?\s*\n?\s*([A-Za-zñáéíóúÑÁÉÍÓÚ\s]+?)(?:\n|$)',
                r'Visa\s*Type:?\s*([A-Za-z0-9\-\s]+)',
            ],
            'destination_country': [
                r'Pa[ií]s\s*de\s*Destino:?\s*\n?\s*([A-Za-zñáéíóúÑÁÉÍÓÚ\s]+?)(?:\n|$)',
                r'Destination:?\s*([A-Za-zñáéíóú\s]+)',
            ],
            'visa_category': [
                r'Categor[ií]a\s*(?:de\s*Visa)?:?\s*\n?\s*([A-Za-z0-9\-\s]+?)(?:\n|$)',
            ],
            'passport_number': [
                r'Pasaporte\s*No\.?:?\s*\n?\s*([A-Z0-9]+)',
                r'Passport\s*No\.?:?\s*([A-Z0-9]+)',
            ],
            'passport_issue_date': [
                r'Fecha\s*de\s*Emisi[oó]n:?\s*\n?\s*(\d{2}/\d{2}/\d{4})',
            ],
            'passport_expiration_date': [
                r'Fecha\s*de\s*Vencimiento:?\s*\n?\s*(\d{2}/\d{2}/\d{4})',
            ],
            'company': [
                r'Empresa\s*Actual:?\s*\n?\s*([A-ZÑÁÉÍÓÚA-zñáéíóú\s\.\,]+?)(?:\n|$)',
            ],
            'position': [
                r'Cargo:?\s*\n?\s*([A-Za-zñáéíóúÑÁÉÍÓÚ\s]+?)(?:\n|$)',
            ],
            'salary': [
                r'Salario\s*Mensual:?\s*\$?([\d,\.]+)',
            ],
            'observations': [
                r'Observaciones:?\s*\n?\s*([\s\S]+?)(?:\n\n\n|$)',
            ],
        },
    }

    # Month mappings for date parsing
    MONTH_MAP = {
        'ENE': '01', 'FEB': '02', 'MAR': '03', 'ABR': '04',
        'MAY': '05', 'JUN': '06', 'JUL': '07', 'AGO': '08',
        'SEP': '09', 'OCT': '10', 'NOV': '11', 'DIC': '12',
        'JAN': '01', 'APR': '04', 'AUG': '08', 'DEC': '12',
    }

    def __init__(self):
        """Initialize PDF extraction service."""
        if not PYMUPDF_AVAILABLE:
            raise ImportError(
                "PyMuPDF is required for PDF extraction. "
                "Install with: pip install PyMuPDF"
            )

    def extract_from_file(self, file_path: str) -> ExtractionResult:
        """Extract data from a PDF file.

        Args:
            file_path: Path to the PDF file.

        Returns:
            ExtractionResult with extracted data and metadata.
        """
        try:
            with open(file_path, 'rb') as f:
                pdf_data = f.read()
            return self.extract_from_bytes(pdf_data)
        except FileNotFoundError:
            return ExtractionResult(
                status=ExtractionStatus.FAILED,
                errors=['Archivo no encontrado']
            )
        except Exception as e:
            return ExtractionResult(
                status=ExtractionStatus.FAILED,
                errors=[f'Error al leer archivo: {str(e)}']
            )

    def extract_from_bytes(self, pdf_data: bytes) -> ExtractionResult:
        """Extract data from PDF bytes.

        Args:
            pdf_data: PDF file content as bytes.

        Returns:
            ExtractionResult with extracted data and metadata.
        """
        result = ExtractionResult(status=ExtractionStatus.SUCCESS)

        # Calculate file hash for duplicate detection
        result.file_hash = self._calculate_hash(pdf_data)

        try:
            # Open PDF document
            doc = fitz.open(stream=pdf_data, filetype="pdf")
            result.page_count = len(doc)

            # Extract text from all pages
            full_text = ""
            for page in doc:
                full_text += page.get_text() + "\n"

            doc.close()

            result.raw_text = full_text

            # Check if document has extractable text
            if len(full_text.strip()) < 50:
                result.status = ExtractionStatus.NO_TEXT
                result.warnings.append(
                    'Documento parece ser escaneado sin OCR. '
                    'El texto no pudo ser extraido automaticamente.'
                )
                return result

            # Detect document type
            result.document_type = self._detect_document_type(full_text)

            if not result.document_type:
                result.status = ExtractionStatus.PARTIAL
                result.warnings.append(
                    'No se pudo determinar el tipo de documento automaticamente.'
                )
                return result

            # Extract fields based on document type
            extracted_data, confidence = self._extract_fields(
                full_text,
                result.document_type
            )

            result.extracted_data = extracted_data
            result.confidence_score = confidence

            if confidence < 0.3:
                result.status = ExtractionStatus.PARTIAL
                result.warnings.append(
                    f'Confianza de extraccion baja ({confidence:.0%}). '
                    'Se recomienda verificacion manual.'
                )

            return result

        except Exception as e:
            return ExtractionResult(
                status=ExtractionStatus.INVALID_PDF,
                errors=[f'Error al procesar PDF: {str(e)}'],
                file_hash=result.file_hash
            )

    def extract_from_base64(self, base64_data: str) -> ExtractionResult:
        """Extract data from base64-encoded PDF.

        Args:
            base64_data: Base64-encoded PDF content.

        Returns:
            ExtractionResult with extracted data and metadata.
        """
        try:
            pdf_bytes = base64.b64decode(base64_data)
            return self.extract_from_bytes(pdf_bytes)
        except Exception as e:
            return ExtractionResult(
                status=ExtractionStatus.FAILED,
                errors=[f'Error al decodificar base64: {str(e)}']
            )

    def _calculate_hash(self, data: bytes) -> str:
        """Calculate SHA-256 hash of data for duplicate detection."""
        return hashlib.sha256(data).hexdigest()

    def _detect_document_type(self, text: str) -> Optional[str]:
        """Detect document type based on text patterns.

        Args:
            text: Extracted text from PDF.

        Returns:
            Document type string or None if not detected.
        """
        text_upper = text.upper()
        scores = {}

        for doc_type, patterns in self.DOCUMENT_TYPE_PATTERNS.items():
            score = 0
            for pattern in patterns:
                matches = re.findall(pattern, text_upper, re.IGNORECASE)
                score += len(matches)
            scores[doc_type] = score

        # Get type with highest score
        if scores:
            best_type = max(scores, key=scores.get)
            if scores[best_type] >= 2:  # Minimum 2 pattern matches
                return best_type

        return None

    def _extract_fields(
        self,
        text: str,
        document_type: str
    ) -> Tuple[Dict[str, Any], float]:
        """Extract fields from text based on document type.

        Args:
            text: Extracted text from PDF.
            document_type: Detected document type.

        Returns:
            Tuple of (extracted_data dict, confidence score).
        """
        patterns = self.EXTRACTION_PATTERNS.get(document_type, {})
        extracted = {}
        fields_found = 0
        total_fields = len(patterns)

        for field_name, field_patterns in patterns.items():
            value = None
            for pattern in field_patterns:
                match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
                if match:
                    value = match.group(1).strip()
                    # Clean up extracted value
                    value = self._clean_value(value, field_name)
                    break

            if value:
                extracted[field_name] = value
                fields_found += 1

        # Calculate confidence score
        confidence = fields_found / total_fields if total_fields > 0 else 0.0

        # Boost confidence if key fields are found
        key_fields = self._get_key_fields(document_type)
        key_found = sum(1 for kf in key_fields if kf in extracted)
        if key_found > 0:
            confidence = min(1.0, confidence + (key_found * 0.1))

        return extracted, confidence

    def _clean_value(self, value: str, field_name: str) -> str:
        """Clean and normalize extracted value."""
        if not value:
            return value

        # Remove extra whitespace
        value = ' '.join(value.split())

        # Parse dates
        if 'date' in field_name.lower():
            value = self._parse_date(value)

        # Parse amounts
        if any(kw in field_name.lower() for kw in ['salary', 'balance', 'amount']):
            value = self._parse_amount(value)

        return value

    def _parse_date(self, date_str: str) -> str:
        """Parse and normalize date string to YYYY-MM-DD."""
        if not date_str:
            return date_str

        date_str = date_str.strip()

        # Try format: DD/MMM/YYYY (e.g., 15/MAR/1985)
        match = re.match(r'(\d{2})/([A-Z]{3})/(\d{4})', date_str.upper())
        if match:
            day, month_str, year = match.groups()
            month = self.MONTH_MAP.get(month_str, month_str)
            return f"{year}-{month}-{day}"

        # Try format: DD/MM/YYYY or DD-MM-YYYY
        match = re.match(r'(\d{2})[-/](\d{2})[-/](\d{4})', date_str)
        if match:
            day, month, year = match.groups()
            return f"{year}-{month}-{day}"

        # Try format: YYYY-MM-DD (already ISO)
        match = re.match(r'(\d{4})-(\d{2})-(\d{2})', date_str)
        if match:
            return date_str

        return date_str

    def _parse_amount(self, amount_str: str) -> str:
        """Parse and normalize monetary amount."""
        # Remove currency symbols and spaces
        clean = re.sub(r'[^\d.,]', '', amount_str)
        # Normalize decimal separator
        clean = clean.replace(',', '')
        return clean

    def _get_key_fields(self, document_type: str) -> List[str]:
        """Get key fields that indicate reliable extraction."""
        key_fields = {
            'passport': ['passport_number', 'surname', 'date_of_birth'],
            'bank_statement': ['account_number', 'final_balance', 'account_holder'],
            'employment_letter': ['employee_name', 'company_name', 'salary'],
            'visa_form': ['full_name', 'visa_type', 'destination_country', 'passport_number'],
        }
        return key_fields.get(document_type, [])

    def check_duplicate(self, file_hash: str, existing_hashes: List[str]) -> bool:
        """Check if document is a duplicate based on hash.

        Args:
            file_hash: SHA-256 hash of the document.
            existing_hashes: List of existing document hashes.

        Returns:
            True if duplicate found, False otherwise.
        """
        return file_hash in existing_hashes

    def validate_extraction(
        self,
        extracted_data: Dict[str, Any],
        document_type: str
    ) -> Tuple[bool, List[str]]:
        """Validate extracted data for completeness and consistency.

        Args:
            extracted_data: Dictionary of extracted fields.
            document_type: Type of document.

        Returns:
            Tuple of (is_valid, list of validation errors).
        """
        errors = []

        # Check required fields
        required = self._get_required_fields(document_type)
        for field in required:
            if field not in extracted_data or not extracted_data[field]:
                errors.append(f'Campo requerido faltante: {field}')

        # Validate dates
        date_fields = [k for k in extracted_data.keys() if 'date' in k.lower()]
        for field in date_fields:
            if not self._is_valid_date(extracted_data.get(field, '')):
                errors.append(f'Fecha invalida en {field}')

        # Validate passport-specific rules
        if document_type == 'passport':
            if 'expiration_date' in extracted_data:
                exp_date = self._parse_to_date(extracted_data['expiration_date'])
                if exp_date and exp_date < date.today():
                    errors.append('Pasaporte vencido')

        return len(errors) == 0, errors

    def _get_required_fields(self, document_type: str) -> List[str]:
        """Get required fields for document type."""
        required = {
            'passport': ['surname', 'passport_number'],
            'bank_statement': ['account_holder', 'account_number'],
            'employment_letter': ['employee_name', 'company_name'],
            'visa_form': ['full_name'],
        }
        return required.get(document_type, [])

    def _is_valid_date(self, date_str: str) -> bool:
        """Check if date string is valid."""
        if not date_str:
            return False
        try:
            # Try ISO format
            datetime.strptime(date_str, '%Y-%m-%d')
            return True
        except ValueError:
            pass
        return False

    def _parse_to_date(self, date_str: str) -> Optional[date]:
        """Parse date string to date object."""
        try:
            return datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return None


# Convenience function for quick extraction
def extract_pdf_data(pdf_data: bytes) -> ExtractionResult:
    """Quick extraction from PDF bytes.

    Args:
        pdf_data: PDF file content as bytes.

    Returns:
        ExtractionResult with extracted data.
    """
    service = PDFExtractionService()
    return service.extract_from_bytes(pdf_data)
