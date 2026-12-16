# Unpack a retail XEX2 (AES encrypted, basic compression) to its PE image.
# usage: xex_unpack.ps1 <default.xex> <out.pe>
param([string]$In, [string]$Out)

function BE32([byte[]]$b, [int]$o) { return ([uint32]$b[$o] -shl 24) -bor ([uint32]$b[$o+1] -shl 16) -bor ([uint32]$b[$o+2] -shl 8) -bor [uint32]$b[$o+3] }
function BE16([byte[]]$b, [int]$o) { return ([uint32]$b[$o] -shl 8) -bor [uint32]$b[$o+1] }

$d = [IO.File]::ReadAllBytes($In)
$peOff = BE32 $d 8
$secOff = BE32 $d 16
$nhdr = BE32 $d 20
$ff = 0
for ($i = 0; $i -lt $nhdr; $i++) {
    $k = BE32 $d (24 + 8 * $i)
    if ($k -eq 0x3FF) { $ff = BE32 $d (28 + 8 * $i) }
}
$ffSize = BE32 $d $ff
$enc = BE16 $d ($ff + 4)
$comp = BE16 $d ($ff + 6)
if ($comp -ne 1) { throw "compression $comp not supported (basic only)" }

$retail = [byte[]](0x20,0xB1,0x85,0xA5,0x9D,0x28,0xFD,0xC3,0x40,0x58,0x3F,0xBB,0x08,0x96,0xBF,0x91)
$fileKey = $d[($secOff + 0x150)..($secOff + 0x15F)]

$aes = [Security.Cryptography.Aes]::Create()
$aes.Padding = 'None'
$aes.Key = $retail
$session = $aes.DecryptEcb([byte[]]$fileKey, 'None')

$payload = [byte[]]$d[$peOff..($d.Length - 1)]
if ($enc -eq 1) {
    $aes.Key = $session
    $n = $payload.Length - ($payload.Length % 16)
    $dec = $aes.DecryptCbc([byte[]]$payload[0..($n - 1)], [byte[]]::new(16), 'None')
} else {
    $dec = $payload
}

$ms = [IO.MemoryStream]::new()
$src = 0
for ($o = $ff + 8; $o -lt $ff + $ffSize; $o += 8) {
    $dataSize = BE32 $d $o
    $zeroSize = BE32 $d ($o + 4)
    $ms.Write($dec, $src, $dataSize)
    $src += $dataSize
    if ($zeroSize -gt 0) { $ms.Write([byte[]]::new($zeroSize), 0, $zeroSize) }
}
[IO.File]::WriteAllBytes($Out, $ms.ToArray())
"wrote $Out ($($ms.Length) bytes); first bytes: " + [BitConverter]::ToString($ms.ToArray()[0..3])
