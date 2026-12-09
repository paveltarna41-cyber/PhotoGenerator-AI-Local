from pathlib import Path
import sys
import re
root=Path(sys.argv[1] if len(sys.argv)>1 else 'upstream')/'app'
src=root/'src/main'
base=src/'java/io/github/xororz/localdream'
def edit(p, pairs):
    s=p.read_text()
    for a,b in pairs:
        if s.count(a)!=1: raise RuntimeError(f'Unexpected source: {p}: {a}')
        s=s.replace(a,b,1)
    p.write_text(s)
edit(src/'AndroidManifest.xml', [('    <uses-permission android:name="android.permission.INTERNET" />','    <uses-permission android:name="android.permission.WAKE_LOCK" />\n    <uses-permission android:name="android.permission.INTERNET" />')])
manifest = src/'AndroidManifest.xml'
xml = manifest.read_text()
def keep_service(match):
    tag = match.group(0)
    if 'BackgroundGenerationService' not in tag:
        return tag
    if 'android:stopWithTask=' in tag:
        return re.sub(r'android:stopWithTask="[^"]*"', 'android:stopWithTask="false"', tag)
    return tag.replace('<service', '<service android:stopWithTask="false"', 1)
xml, count = re.subn(r'<service\b[^>]*>', keep_service, xml)
if not re.search(r'<service\b[^>]*BackgroundGenerationService', xml):
    raise RuntimeError('BackgroundGenerationService not found in manifest')
manifest.write_text(xml)
for name in ['BackgroundGenerationService','ModelDownloadService']:
    p=base/'service'/f'{name}.kt'
    edit(p, [(f'class {name} : Service() {{',f'''class {name} : Service() {{
    private var ultraWakeLock: android.os.PowerManager.WakeLock? = null
    private fun keepCpuAwake() {{
        if (ultraWakeLock?.isHeld == true) return
        val pm = getSystemService(POWER_SERVICE) as android.os.PowerManager
        ultraWakeLock = pm.newWakeLock(android.os.PowerManager.PARTIAL_WAKE_LOCK, "PhotoGenerator: {name}").apply {{
            setReferenceCounted(false)
            {"acquire()" if name == "BackgroundGenerationService" else "acquire(60L * 60L * 1000L)"}
        }}
    }}'''),('        super.onDestroy()','        ultraWakeLock?.let { if (it.isHeld) it.release() }\n        ultraWakeLock = null\n        super.onDestroy()')])
    if name=='BackgroundGenerationService':
        edit(p,[('        val negativePrompt = intent.getStringExtra("negative_prompt") ?: ""','''        keepCpuAwake()
        val negativePrompt = intent.getStringExtra("negative_prompt").orEmpty().ifBlank {
            "blurry, low quality, watermark, text, bad anatomy, extra fingers, extra limbs, distorted face, duplicate"
        }''')])
    else:
        edit(p,[('import kotlinx.coroutines.cancel','import kotlinx.coroutines.cancel\nimport kotlinx.coroutines.ensureActive'),('                startDownload(modelId, modelName, fileUrl, isZip, isNpu, modelType)','                keepCpuAwake()\n                startDownload(modelId, modelName, fileUrl, isZip, isNpu, modelType)'),('.readTimeout(30, TimeUnit.SECONDS)','.readTimeout(60, TimeUnit.SECONDS)\n        .retryOnConnectionFailure(true)'),('ByteArray(32 * 1024)','ByteArray(256 * 1024)'),('                    while (input.read(buffer).also { bytes = it } != -1) {','                    while (input.read(buffer).also { bytes = it } != -1) {\n                        kotlinx.coroutines.currentCoroutineContext().ensureActive()')])
edit(base/'ui/screens/ModelRunScreen.kt',[('var steps by remember { mutableStateOf(20f) }','var steps by remember { mutableStateOf(10f) }')])
edit(root/'build.gradle.kts',[('versionCode = 62','versionCode = 64'),('versionName = "2.4.3"','versionName = "2.2-local-ultra"')])
print('Background Ultra 2.2 patch applied')
