# Generates the WAV fixtures used by tests/test_listener.py with Windows TTS
# (offline, System.Speech, voice "Microsoft Zira Desktop"). Run once:
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File tests\fixtures\make_fixtures.ps1
#
# Output is 16000 Hz / mono / int16 -- exactly what the listener's mic stream
# delivers (sounddevice.RawInputStream(samplerate=16000, dtype="int16", channels=1)).
# Each file ends with trailing silence so Vosk sees the end of speech and emits a
# Result(); the listener deliberately does not use FinalResult().
#
# API docs: System.Speech.Synthesis.SpeechSynthesizer.SetOutputToWaveFile
#   https://learn.microsoft.com/en-us/dotnet/api/system.speech.synthesis.speechsynthesizer.setoutputtowavefile
#   https://learn.microsoft.com/en-us/dotnet/api/system.speech.audioformat.speechaudioformatinfo
Add-Type -AssemblyName System.Speech

$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(
    16000,
    [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
    [System.Speech.AudioFormat.AudioChannel]::Mono)

$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.SelectVoice("Microsoft Zira Desktop")

function Speak-Fixture([string]$Name, [string]$Inner) {
    $path = Join-Path $PSScriptRoot $Name
    $ssml = "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>$Inner</speak>"
    $synth.SetOutputToWaveFile($path, $format)
    $synth.SpeakSsml($ssml)
    $synth.SetOutputToNull()
    Write-Host "wrote $path"
}

$BREAK = "<break time='1500ms'/>"

# (a) the trigger phrase
Speak-Fixture "phrase.wav" "discord clip that$BREAK"
# (b) unrelated English speech
Speak-Fixture "other.wav" "the weather is nice today$BREAK"
# (c) the phrase twice, separated by silence -- both inside the 3 s cooldown
Speak-Fixture "phrase_twice.wav" "discord clip that$BREAK discord clip that$BREAK"
# (d) a second command phrase of ordinary English words
Speak-Fixture "phrase_b.wav" "play some music$BREAK"
# (e) command A then command B, separated by silence -- inside A's 3 s cooldown
Speak-Fixture "phrase_then_b.wav" "discord clip that$BREAK play some music$BREAK"
