import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import '../api.dart';
import '../voice.dart';
import 'ask.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  bool _busy = false;
  String _status = 'Choose a bank statement to begin. A PDF or a photo works.';

  bool get _screenReader => MediaQuery.of(context).accessibleNavigation;

  Future<void> _say(String text) async {
    setState(() => _status = text); // live region: TalkBack reads this
    if (!_screenReader) await Voice.instance.speak(text); // otherwise TalkBack speaks it, never both
  }

  Future<void> _pick() async {
    final file = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: ['pdf', 'jpg', 'jpeg', 'png'],
    );
    if (file == null) return; // user cancelled
    final List<int> bytes;
    try {
      bytes = await file.readAsBytes();
    } catch (_) {
      await _say('Sorry, that file could not be opened. Please try another one.');
      return;
    }
    setState(() => _busy = true);
    await _say('Reading your statement. This can take a little while for photos. Please wait.');
    try {
      final up = await Api.upload(file.name, bytes);
      var intro = 'Statement loaded. ${up.count} transactions. '
          'Money in ${naira(up.totalIn)}. Money out ${naira(up.totalOut)}.';
      if (up.skippedRows > 0) {
        intro += ' Warning: ${up.skippedRows} rows could not be read.';
      }
      if (!up.balancesOk || up.anomalies.isNotEmpty) {
        intro += ' Some figures could not be checked, so please treat them with care.';
      }
      if (!mounted) return;
      setState(() => _busy = false);
      await Navigator.push(
          context, MaterialPageRoute(builder: (_) => AskScreen(items: up.items, intro: intro)));
      if (mounted) await _say('Choose a bank statement to begin.');
    } on ApiException catch (e) {
      if (!mounted) return;
      setState(() => _busy = false);
      await _say(e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Semantics(header: true, child: const Text('AccessPath'))),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text('Your money, read to you.', style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 24),
              Semantics(liveRegion: true, child: Text(_status, style: Theme.of(context).textTheme.bodyLarge)),
              const Spacer(),
              if (_busy) const Center(child: CircularProgressIndicator()),
              const SizedBox(height: 16),
              FilledButton(
                onPressed: _busy ? null : _pick,
                child: const Text('Choose a bank statement'),
              ),
              const SizedBox(height: 24),
            ],
          ),
        ),
      ),
    );
  }
}
