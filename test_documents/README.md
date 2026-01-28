# Documentos de Prueba para Extraccion de PDF

Esta carpeta contiene plantillas LaTeX para generar PDFs de prueba que permiten verificar el funcionamiento del servicio de extraccion de datos.

## Plantillas Disponibles

1. **passport_template.tex** - Pasaporte mexicano con datos de prueba
2. **bank_statement_template.tex** - Estado de cuenta bancario
3. **employment_letter_template.tex** - Carta laboral / Constancia de trabajo

## Como Generar los PDFs

### Requisitos
- LaTeX instalado (TexLive, MiKTeX, o similar)
- pdflatex disponible en el PATH

### Comandos

```bash
# Generar pasaporte
pdflatex passport_template.tex

# Generar estado de cuenta
pdflatex bank_statement_template.tex

# Generar carta laboral
pdflatex employment_letter_template.tex
```

### En Windows (con MiKTeX)
```cmd
pdflatex passport_template.tex
pdflatex bank_statement_template.tex
pdflatex employment_letter_template.tex
```

### En Linux (con TexLive)
```bash
pdflatex passport_template.tex
pdflatex bank_statement_template.tex
pdflatex employment_letter_template.tex
```

## Datos de Prueba Incluidos

### Pasaporte
- **Nombre**: JUAN CARLOS PEREZ LOPEZ
- **Numero**: G12345678
- **Fecha Nacimiento**: 15/MAR/1985
- **Fecha Vencimiento**: 01/ENE/2030
- **Nacionalidad**: MEXICANA

### Estado de Cuenta
- **Titular**: JUAN CARLOS PEREZ LOPEZ
- **Cuenta**: 0123-4567-8901-2345
- **CLABE**: 012345678901234567
- **Saldo Final**: $57,730.50
- **Banco**: BANCO NACIONAL DE MEXICO

### Carta Laboral
- **Empleado**: JUAN CARLOS PEREZ LOPEZ
- **Empresa**: TECNOLOGIA GLOBAL S.A. DE C.V.
- **Cargo**: DESARROLLADOR DE SOFTWARE SENIOR
- **Salario**: $45,000.00 MXN
- **Fecha Ingreso**: 15 de Marzo de 2020

## Uso en el Sistema

1. Genera los PDFs usando los comandos anteriores
2. Inicia el servidor Django: `python manage.py runserver`
3. Ve a la seccion de carga de documentos
4. Arrastra los PDFs generados a la zona de carga
5. El sistema deberia detectar automaticamente:
   - Tipo de documento
   - Datos extraidos
   - Nivel de confianza

## Notas

- Estos documentos son **FICTICIOS** y solo para pruebas
- Los datos no corresponden a personas reales
- No usar en produccion ni para fines legales
