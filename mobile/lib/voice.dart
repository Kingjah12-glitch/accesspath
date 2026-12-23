import 'package:flutter_tts/flutter_tts.dart';
import 'package:speech_to_text/speech_to_text.dart';

/// Phone's built-in voices (English). Igbo/Pidgin audio comes later via a speech service.
class Voice {
  Voice._();
  static final Voice instance = Voice._();

  final FlutterTts _tts = FlutterTts();
  final SpeechToText _stt = SpeechToText();
  bool _ttsReady = false;
  bool _sttReady = false;

  Future<void> _initTts() async {
    if (_ttsReady) return;
    await _tts.setSpeechRate(0.45);
    for (final l in ['en-NG', 'en-GB', 'en-US']) {
      if (await _tts.isLanguageAvailable(l) == true) {
        await _tts.setLanguage(l);
        break;
      }
    }
    _ttsReady = true;
  }

  Future<void> speak(String text) async {
    await _initTts();
    await _tts.stop();
    await _tts.speak(text);
  }

  Future<void> stopSpeaking() => _tts.stop();

  /// Returns false if the microphone/recogniser is unavailable or permission was refused.
  Future<bool> listen(void Function(String text, bool done) onResult) async {
    if (!_sttReady) _sttReady = await _stt.initialize();
    if (!_sttReady) return false;
    await _tts.stop(); // do not hear ourselves
    await _stt.listen(
      onResult: (r) => onResult(r.recognizedWords, r.finalResult),
      listenFor: const Duration(seconds: 20),
      pauseFor: const Duration(seconds: 3),
    );
    return true;
  }

  Future<void> stopListening() => _stt.stop();
  bool get isListening => _stt.isListening;
}
