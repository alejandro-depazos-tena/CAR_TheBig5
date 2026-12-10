# Laboratorio 2 · Actualiza el índice y los campos de la memoria con Word y la exporta a PDF.
# Uso (PowerShell en Windows, con Word instalado):
#   powershell -ExecutionPolicy Bypass -File memoria_pdf.ps1 ENTRADA.docx SALIDA.docx SALIDA.pdf
# python-docx no sabe paginar: el índice, los números de figura y de página los calcula Word.
param(
    [Parameter(Mandatory = $true)][string]$Entrada,
    [Parameter(Mandatory = $true)][string]$SalidaDocx,
    [Parameter(Mandatory = $true)][string]$SalidaPdf
)
$ErrorActionPreference = "Stop"
$Entrada = (Resolve-Path $Entrada).Path
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Entrada, $false, $false, $false)
    [void]$doc.Fields.Update()
    foreach ($toc in $doc.TablesOfContents) { [void]$toc.Update() }
    # segunda pasada: el índice cambia la paginación y los números de página del índice
    [void]$doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) { [void]$toc.Update() }
    [void]$doc.Fields.Update()
    $doc.SaveAs2($SalidaDocx, 16)
    $doc.ExportAsFixedFormat($SalidaPdf, 17, $false, 0, 0, 0, 0, 0, $true, $true, 1)
    "Paginas: " + $doc.ComputeStatistics(2)
    $doc.Close($false)
}
finally {
    $word.Quit()
    [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
