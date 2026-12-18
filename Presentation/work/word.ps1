$ErrorActionPreference='Stop'
$word=New-Object -ComObject Word.Application
$word.Visible=$false
try {
foreach ($n in @('script','viva')){
 $d=$word.Documents.Open((Resolve-Path "$n.docx").Path,$false,$true)
 $d.ExportAsFixedFormat("$($PWD.Path)\$n.pdf",17)
 $d.Close(0)
 pdftoppm -scale-to 890 -png "$n.pdf" "$n"
}
}finally{$word.Quit(0)}
