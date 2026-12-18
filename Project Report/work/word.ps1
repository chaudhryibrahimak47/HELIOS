param($name="template-copy",$out="orig",$update=$false)
$ErrorActionPreference='Stop'
$wd=New-Object -ComObject Word.Application
$wd.Visible=$false
$wd.DisplayAlerts=0
try{
 $d=$wd.Documents.Open((Resolve-Path "$name.docx").Path,$false,(!$update))
 if($update){
 $d.Fields.Update() | Out-Null
 $d.Repaginate()
 foreach ($table in $d.TablesOfContents) {$table.Update(); $table.UpdatePageNumbers()}
 $d.Save()
 }
 $d.ExportAsFixedFormat("$($PWD.Path)\$out.pdf",17)
 Write-Output "pages $($d.ComputeStatistics(2)) toc $($d.TablesOfContents.Count)"
 $d.Close(0)
} finally {$wd.Quit(0)}
pdftoppm -scale-to 922 -png "$out.pdf" "$out"
