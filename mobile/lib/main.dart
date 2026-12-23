import 'package:flutter/material.dart';
import 'screens/home.dart';

void main() => runApp(const AccessPathApp());

class AccessPathApp extends StatelessWidget {
  const AccessPathApp({super.key});

  @override
  Widget build(BuildContext context) {
    const yellow = Color(0xFFFFD600); // high contrast on black
    final shape = RoundedRectangleBorder(borderRadius: BorderRadius.circular(16));
    return MaterialApp(
      title: 'AccessPath',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        brightness: Brightness.dark,
        scaffoldBackgroundColor: Colors.black,
        colorScheme: const ColorScheme.dark(primary: yellow, onPrimary: Colors.black, surface: Colors.black),
        textTheme: const TextTheme(
          bodyLarge: TextStyle(fontSize: 22),
          bodyMedium: TextStyle(fontSize: 20),
          titleLarge: TextStyle(fontSize: 28, fontWeight: FontWeight.bold),
        ),
        filledButtonTheme: FilledButtonThemeData(
          style: FilledButton.styleFrom(
            minimumSize: const Size.fromHeight(76),
            textStyle: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
            shape: shape,
          ),
        ),
        outlinedButtonTheme: OutlinedButtonThemeData(
          style: OutlinedButton.styleFrom(
            minimumSize: const Size.fromHeight(64),
            textStyle: const TextStyle(fontSize: 20),
            side: const BorderSide(color: yellow, width: 2),
            foregroundColor: yellow,
            shape: shape,
          ),
        ),
      ),
      home: const HomeScreen(),
    );
  }
}
