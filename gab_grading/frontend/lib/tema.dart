import 'package:flutter/material.dart';

// A identidade visual do GabGrading, num lugar só: as cores e o jeito dos
// campos, dos botões e dos cartões. O main.dart entrega este tema ao
// MaterialApp, e todas as telas o herdam sem repetir nada.
class Cores {
  // O azul-aço do protótipo: botões, links e o logotipo.
  static const azul = Color(0xFF34628F);
  // O azul-marinho do nome e dos títulos.
  static const marinho = Color(0xFF16324F);
  // O verde de "acertou": o que é correção (o Grading do nome, o atalho Corrigir).
  static const verde = Color(0xFF1D8F5E);
  // O fundo azul-claríssimo das telas e o azul-claro dos cartões do início.
  static const fundo = Color(0xFFF3F6FB);
  static const cartao = Color(0xFFE7EEF7);
}

final temaGabGrading = ThemeData(
  // O seed gera a paleta inteira do Material a partir do azul-aço; o primary e o
  // secondary fixam as duas cores da marca.
  colorScheme: ColorScheme.fromSeed(
    seedColor: Cores.azul,
    primary: Cores.azul,
    secondary: Cores.verde,
  ),
  scaffoldBackgroundColor: Cores.fundo,
  appBarTheme: const AppBarTheme(
    backgroundColor: Colors.white,
    foregroundColor: Cores.marinho,
    elevation: 0,
    scrolledUnderElevation: 1,
  ),
  // Os campos: brancos, com os cantos arredondados, como no protótipo.
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: Colors.white,
    border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
  ),
  // Os botões principais: azul-aço, em forma de pílula.
  elevatedButtonTheme: ElevatedButtonThemeData(
    style: ElevatedButton.styleFrom(
      backgroundColor: Cores.azul,
      foregroundColor: Colors.white,
      shape: const StadiumBorder(),
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
    ),
  ),
  cardTheme: CardThemeData(
    elevation: 0,
    color: Colors.white,
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
  ),
  // Os avisos (SnackBar) flutuam acima do rodapé, com os cantos arredondados.
  snackBarTheme: const SnackBarThemeData(behavior: SnackBarBehavior.floating),
);
