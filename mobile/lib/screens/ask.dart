import 'package:flutter/material.dart';
import '../api.dart';
import '../voice.dart';

// Phrased to match what the backend can answer today: summary, matching keyword, above an amount.
const _quick = <String>[
  'Give me a summary of my statement',
  'Show my transfers',
  'Show my airtime purchases',
  'Show everything above 10,000',
];

class AskScreen extends StatefulWidget {
  final List<dynamic> items;
  final String intro;
  const AskScreen({super.key, required this.items, required this.intro});
  @override
  State<AskScreen> createState() => _AskScreenState();
}

class _AskScreenState extends State<AskScreen> {
  final _controller = TextEditingController();
  String _answer = '';
  List<String> _lines = [];
  bool _busy = false;
  bool _listening = false;

  bool get _screenReader => MediaQuery.of(context).accessibleNavigation;

  @override
  void initState() {
    super.initState();
    _answer = widget.intro;
    WidgetsBinding.instance.addPostFrameCallback((_) => _speak(widget.intro));
  }

  @override
  void dispose() {
    Voice.instance.stopSpeaking();
    Voice.instance.stopListening();
    _controller.dispose();
    super.dispose();
  }

  Future<void> _speak(String text) async {
    if (!mounted || _screenReader) return; // TalkBack reads the live region itself
    await Voice.instance.speak(text);
  }

  Future<void> _ask(String question) async {
    final q = question.trim();
    if (q.isEmpty) return;
    setState(() {
      _busy = true;
      _answer = 'Working on it.';
      _lines = [];
    });
    try {
      final a = await Api.ask(widget.items, q);
      if (!mounted) return;
      setState(() {
        _answer = a.text;
        _lines = a.lines;
      });
      await _speak(a.lines.isEmpty ? a.text : '${a.text} Tap read the transactions to hear them.');
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _answer = e.message);
      await _speak(e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _readLines() async {
    final shown = _lines.take(8).toList();
    final more = _lines.length - shown.length;
    final text = '${shown.join('. ')}.${more > 0 ? ' And $more more.' : ''}';
    await Voice.instance.speak(text);
  }

  Future<void> _toggleListen() async {
    if (_listening) {
      await Voice.instance.stopListening();
      setState(() => _listening = false);
      return;
    }
    final ok = await Voice.instance.listen((text, done) {
      if (!mounted) return;
      _controller.text = text;
      if (done) {
        setState(() => _listening = false);
        _ask(text);
      }
    });
    if (!mounted) return;
    if (!ok) {
      setState(() => _answer = 'Voice input is not available. Please type your question or use a quick question.');
      await _speak(_answer);
    } else {
      setState(() => _listening = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Semantics(header: true, child: const Text('Ask about your statement'))),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Semantics(
              liveRegion: true,
              label: 'Answer. $_answer',
              child: ExcludeSemantics(
                child: Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                      border: Border.all(color: Colors.white, width: 2), borderRadius: BorderRadius.circular(16)),
                  child: Text(_answer, style: Theme.of(context).textTheme.bodyLarge),
                ),
              ),
            ),
            const SizedBox(height: 20),
            FilledButton.icon(
              onPressed: _busy ? null : _toggleListen,
              icon: Icon(_listening ? Icons.stop : Icons.mic, size: 32),
              label: Text(_listening ? 'Stop listening' : 'Speak your question'),
            ),
            const SizedBox(height: 12),
            OutlinedButton(
              onPressed: _busy || _answer.isEmpty ? null : () => Voice.instance.speak(_answer),
              child: const Text('Repeat the answer'),
            ),
            if (_lines.isNotEmpty) ...[
              const SizedBox(height: 12),
              OutlinedButton(onPressed: _readLines, child: const Text('Read the transactions')),
            ],
            const SizedBox(height: 20),
            Semantics(header: true, child: Text('Quick questions', style: Theme.of(context).textTheme.titleLarge)),
            const SizedBox(height: 8),
            for (final q in _quick)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: OutlinedButton(onPressed: _busy ? null : () => _ask(q), child: Text(q)),
              ),
            const SizedBox(height: 12),
            TextField(
              controller: _controller,
              style: const TextStyle(fontSize: 22),
              decoration: const InputDecoration(labelText: 'Or type your question', border: OutlineInputBorder()),
              textInputAction: TextInputAction.send,
              onSubmitted: _ask,
            ),
            const SizedBox(height: 10),
            FilledButton(onPressed: _busy ? null : () => _ask(_controller.text), child: const Text('Ask')),
            if (_lines.isNotEmpty) ...[
              const SizedBox(height: 20),
              Semantics(header: true, child: Text('Transactions found', style: Theme.of(context).textTheme.titleLarge)),
              const SizedBox(height: 8),
              for (final s in _lines.take(25)) Padding(padding: const EdgeInsets.only(bottom: 8), child: Text(s)),
            ],
          ],
        ),
      ),
    );
  }
}
