// O simulado como o app o conhece: o mesmo SimuladoPublico que a API devolve.
class Simulado {
  Simulado({
    required this.id,
    required this.identificacao,
    required this.dataAplicacao,
    required this.ativo,
    this.primeiraQuestao = 1,
    this.tipoDivisao,
    this.dadosDivisao,
  });

  final int id;
  final String identificacao;
  final DateTime dataAplicacao;
  final bool ativo;

  // O número da primeira questão, como no caderno de prova (o ENEM Dia 2
  // começa na 91). As questões seguintes vêm em sequência a partir dele.
  final int primeiraQuestao;

  // A divisão de área (RN-25), as duas null quando o simulado não tem:
  // tipoDivisao é 'faixa', 'lista_explicita' ou 'unica', e dadosDivisao é o
  // JSON daquele tipo, como a API guarda. Quem entende cada formato é a API (o
  // criar de cada divisão); o app só monta e mostra.
  final String? tipoDivisao;
  final Map<String, dynamic>? dadosDivisao;

  // Monta um Simulado a partir de um item do JSON da API:
  // {"id": 1, "identificacao": "ENEM 2025", "data_aplicacao": "2025-11-09", ...}.
  // O que o app não usa (o usuario_id) fica de fora. A data chega como texto
  // 'aaaa-mm-dd', e o DateTime.parse a transforma numa data de verdade.
  factory Simulado.fromJson(Map<String, dynamic> json) {
    return Simulado(
      id: json['id'],
      identificacao: json['identificacao'],
      dataAplicacao: DateTime.parse(json['data_aplicacao']),
      ativo: json['ativo'],
      // ?? 1: um JSON antigo, sem o campo, vale como antes (começa em 1).
      primeiraQuestao: json['primeira_questao'] ?? 1,
      tipoDivisao: json['tipo_divisao'],
      dadosDivisao: json['dados_divisao'],
    );
  }

  // A data como a pessoa lê: dd/mm/aaaa.
  String get dataFormatada => formatarData(dataAplicacao);

  // A divisão de área como a pessoa lê, para o detalhe do simulado. O app não
  // decide nada com ela: só descreve o que a API guardou.
  String get divisaoDescrita {
    final dados = dadosDivisao;
    if (tipoDivisao == null || dados == null) {
      return 'Sem divisão: o componente é escolhido em cada questão';
    }
    switch (tipoDivisao) {
      case 'faixa':
        final faixas = [
          for (final faixa in dados['faixas']) '${faixa['componente']} de ${faixa['inicio']} a ${faixa['fim']}',
        ];
        return 'Por faixas: ${faixas.join('; ')}';
      case 'unica':
        return 'Área única: ${dados['componente']}';
      default:
        return 'Lista explícita: ${(dados['mapa'] as Map).length} questão(ões)';
    }
  }
}

String _doisDigitos(int numero) => numero.toString().padLeft(2, '0');

// A data como a pessoa lê e escreve: dd/mm/aaaa.
String formatarData(DateTime data) {
  return '${_doisDigitos(data.day)}/${_doisDigitos(data.month)}/${data.year}';
}

// A data como a API espera no JSON: aaaa-mm-dd.
String dataParaApi(DateTime data) {
  return '${data.year}-${_doisDigitos(data.month)}-${_doisDigitos(data.day)}';
}

// Lê o que a pessoa digitou (dd/mm/aaaa). Devolve null se não for uma data de
// verdade: letras, partes faltando, ou um dia que não existe, como 31/02. O
// DateTime "arruma" o 31/02 para março sozinho, por isso o dia, o mês e o ano
// são conferidos de volta.
DateTime? lerData(String texto) {
  final partes = texto.trim().split('/');
  if (partes.length != 3 || partes[2].length != 4) {
    return null;
  }
  final dia = int.tryParse(partes[0]);
  final mes = int.tryParse(partes[1]);
  final ano = int.tryParse(partes[2]);
  if (dia == null || mes == null || ano == null) {
    return null;
  }
  final data = DateTime(ano, mes, dia);
  if (data.day != dia || data.month != mes || data.year != ano) {
    return null;
  }
  return data;
}
