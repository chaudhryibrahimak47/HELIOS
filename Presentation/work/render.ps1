param($Name='draft.pptx',$out='preview')
$ErrorActionPreference='Stop'
$here=(Get-Location).Path
$path=(Resolve-Path $Name).Path
$app=New-Object -ComObject PowerPoint.Application
$deck=$app.Presentations.Open($path,-1,0,0)
try {
 Write-Output "Slides $($deck.Slides.Count)"
 $deck.SaveAs("$here\$out.pdf",32)
 foreach ($slide in $deck.Slides){
   $slide.Export("$here\$out$($slide.SlideIndex).png","PNG",1280,720)
   foreach($shape in $slide.Shapes){
     if ($shape.HasTextFrame -and $shape.TextFrame.HasText){
       $t=$shape.TextFrame2.TextRange
       if($t.BoundHeight -gt $shape.Height+2 -or $t.BoundWidth -gt $shape.Width+2){Write-Output "$($slide.SlideIndex) overflow $($shape.Name) $($t.BoundHeight) vs $($shape.Height)"}
     }
   }
 }
} finally {$deck.Close()}
