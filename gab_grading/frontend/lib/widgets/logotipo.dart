import 'package:flutter/material.dart';

import '../tema.dart';

// O logotipo do GabGrading: o quadrado azul com a lista e o visto (o gabarito
// conferido) e o nome, com o "Grading" (a correção) em verde. O tamanho muda
// conforme o lugar: grande no login, pequeno na barra de cima.
class Logotipo extends StatelessWidget {
  const Logotipo({super.key, this.tamanho = 40});

  // O lado do quadrado do ícone; o nome acompanha a proporção.
  final double tamanho;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: tamanho,
          height: tamanho,
          decoration: BoxDecoration(
            color: Cores.azul,
            borderRadius: BorderRadius.circular(tamanho * 0.25),
          ),
          child: Icon(Icons.checklist_rtl, color: Colors.white, size: tamanho * 0.6),
        ),
        SizedBox(width: tamanho * 0.3),
        // Flexible + FittedBox: numa tela estreita, o nome encolhe para caber, em
        // vez de passar da borda. Text.rich junta pedaços de texto com estilos
        // diferentes numa linha só.
        Flexible(
          child: FittedBox(
            fit: BoxFit.scaleDown,
            child: Text.rich(
              TextSpan(
                style: TextStyle(fontSize: tamanho * 0.6, fontWeight: FontWeight.bold, color: Cores.marinho),
                children: const [
                  TextSpan(text: 'Gab'),
                  TextSpan(text: 'Grading', style: TextStyle(color: Cores.verde)),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }
}
