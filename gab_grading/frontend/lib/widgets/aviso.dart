import 'package:flutter/material.dart';

// O aviso de cada ação: uma faixa embaixo da tela (o SnackBar), verde quando
// deu certo e vermelha quando não deu. Ela some sozinha depois de uns segundos.
//
// Quem mostra a faixa é o ScaffoldMessenger do app inteiro, e não a tela que
// chamou: por isso o aviso continua aparecendo depois que o formulário fecha
// (o "Simulado salvo" aparece em cima da lista). O aviso novo toma o lugar do
// anterior, em vez de entrar numa fila.
void avisar(BuildContext context, String texto, {bool erro = false}) {
  final mensageiro = ScaffoldMessenger.of(context);
  mensageiro.hideCurrentSnackBar();
  mensageiro.showSnackBar(
    SnackBar(
      content: Text(texto),
      backgroundColor: erro ? Colors.red : Colors.green,
    ),
  );
}
