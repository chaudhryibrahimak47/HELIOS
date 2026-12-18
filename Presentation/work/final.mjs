import {pathToFileURL} from 'node:url'
import path from 'node:path'
const skill=process.argv[2],D=process.cwd()
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,"container_tools/artifact_tool_utils.mjs")).href)
const out=process.argv[4]||'check'
try{
await finalizePresentation({explicitTotalSlideCount:12,requiredNativeChartOwnerSlides:[3,4,6,7,8,9,10],materializeLiteralChartWorkbooks:true,nativeChartTargetApplication:'powerpoint',
workspaceDir:path.dirname(D),candidatePath:path.join(D,'draft.pptx'),finalPath:path.resolve(out+'.pptx'),
pythonExecutable:process.argv[3],integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit'],fontPolicy:{basis:'design',families:['Segoe UI']},verifyArtifactToolImport:true,receiptPath:path.join(D,path.basename(out)+'.validation.json')});console.log('ready')
}catch(e){console.log(e.message.slice(0,6000))}

