from pathlib import Path
import sys
import re

app = Path(sys.argv[1] if len(sys.argv)>1 else 'upstream') / 'app'
p = app/'src/main/java/io/github/xororz/localdream/service/BackgroundGenerationService.kt'
s = p.read_text()

def replace(a,b):
    global s
    if s.count(a)!=1:
        raise RuntimeError('Unexpected upstream: '+a)
    s=s.replace(a,b,1)

replace('        width: Int,\n        height: Int,','        requestedWidth: Int,\n        requestedHeight: Int,')

replace('            updateState(GenerationState.Progress(0f))','''            val safeTextMode = image == null && mask == null
            val maxSide = maxOf(requestedWidth, requestedHeight)
            if (!safeTextMode && maxSide > 320) {
                throw IOException("Для img2img выберите размер до 320×320")
            }
            val ratio = minOf(1.0, 320.0 / maxSide.coerceAtLeast(1))
            val width = if (ratio < 1.0) ((requestedWidth * ratio).toInt() / 64 * 64).coerceAtLeast(64) else requestedWidth
            val height = if (ratio < 1.0) ((requestedHeight * ratio).toInt() / 64 * 64).coerceAtLeast(64) else requestedHeight
            updateState(GenerationState.Progress(0f))''')

replace('val showProcess = preferences.getBoolean("show_diffusion_process", false)','val showProcess = false')

replace('put("use_opencl", useOpenCL)','put("use_opencl", false)')

replace('                                            bitmap,\n                                            returnedSeed','''                                            if (bitmap.width != requestedWidth || bitmap.height != requestedHeight) {
                                                Bitmap.createScaledBitmap(bitmap, requestedWidth.coerceIn(64, 1024), requestedHeight.coerceIn(64, 1024), true)
                                            } else bitmap,
                                            returnedSeed''')

replace('''        if (_generationState.value is GenerationState.Error) {
            resetState()
        }
''','')

p.write_text(s)

g=app/'build.gradle.kts'
t=g.read_text()

t,n=re.subn(r'versionCode\s*=\s*(?:62|63|64)\b','versionCode = 65',t)
if n!=1:
    raise RuntimeError('Unexpected versionCode')

t,n=re.subn(r'versionName\s*=\s*"[^"\n]+"','versionName = "2.3-local-memory"',t,count=1)
if n!=1:
    raise RuntimeError('Missing versionName')

g.write_text(t)

print('Memory Ultra 2.3 applied')
