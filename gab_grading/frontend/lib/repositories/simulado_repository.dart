import 'dart:convert';

import 'package:http/http.dart' as http;

import '../models/simulado.dart';
import 'usuario_repository.dart';

// O repositório dos simulados: como o do usuário, o único que sabe endereço,
// HTTP e JSON. O endereço da API e a RecusaDaApi vêm do usuario_repository.
class SimuladoRepository {
  SimuladoRepository({http.Client? cliente}) : cliente = cliente ?? http.Client();

  final http.Client cliente;

  // GET /simulados/, com o token no cabeçalho, como o quemSouEu: a API devolve
  // só os simulados do dono do token. Com uma busca, o endereço ganha o
  // ?identificacao=..., e a API devolve só os que têm aquele pedaço (RN-14).
  // A resposta é uma LISTA em JSON, e cada item vira um Simulado.
  Future<List<Simulado>> listar(String token, {String busca = ''}) async {
    var endereco = Uri.parse('$enderecoDaApi/simulados/');
    if (busca.isNotEmpty) {
      // O replace monta o ?identificacao=... e codifica o espaço e o acento.
      endereco = endereco.replace(queryParameters: {'identificacao': busca});
    }
    final resposta = await cliente.get(
      endereco,
      headers: {'Authorization': 'Bearer $token'},
    );
    if (resposta.statusCode != 200) {
      throw RecusaDaApi(resposta.statusCode, fraseDaApi(resposta.body));
    }
    final itens = jsonDecode(resposta.body);
    return [for (final item in itens) Simulado.fromJson(item)];
  }

  // GET /simulados/{id}: um simulado só, como ele está AGORA no banco. Simulado
  // de outra pessoa, ou que não existe mais, a API responde 404.
  Future<Simulado> buscar(String token, int id) async {
    final resposta = await cliente.get(
      Uri.parse('$enderecoDaApi/simulados/$id'),
      headers: {'Authorization': 'Bearer $token'},
    );
    if (resposta.statusCode != 200) {
      throw RecusaDaApi(resposta.statusCode, fraseDaApi(resposta.body));
    }
    return Simulado.fromJson(jsonDecode(resposta.body));
  }

  // POST /simulados/: o simulado novo vai em JSON no corpo, como no cadastro da
  // conta, e o token no cabeçalho. O dono não vai no corpo: a API o tira do
  // token (RN-05). A divisão de área só vai quando existe: um simulado sem
  // divisão manda o mesmo corpo de sempre. A API responde 201 e o simulado criado.
  Future<Simulado> criar(
    String token,
    String identificacao,
    DateTime data, {
    int primeiraQuestao = 1,
    String? tipoDivisao,
    Map<String, dynamic>? dadosDivisao,
  }) async {
    final resposta = await cliente.post(
      Uri.parse('$enderecoDaApi/simulados/'),
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'identificacao': identificacao,
        'data_aplicacao': dataParaApi(data),
        'primeira_questao': primeiraQuestao,
        // O "if" dentro do mapa: as duas chaves só entram quando há divisão.
        // O ... (spread) despeja o mapinha de dentro no mapa de fora.
        if (tipoDivisao != null) ...{'tipo_divisao': tipoDivisao, 'dados_divisao': dadosDivisao},
      }),
    );
    if (resposta.statusCode != 201) {
      throw RecusaDaApi(resposta.statusCode, fraseDaApi(resposta.body));
    }
    return Simulado.fromJson(jsonDecode(resposta.body));
  }

  // PATCH /simulados/{id}: só o que o formulário edita, a identificação, a
  // data e a divisão. A divisão vai sempre, mesmo null: é assim que se tira a
  // divisão de um simulado. A situação (ativo) não vai: ela muda pelo excluir.
  Future<Simulado> atualizar(
    String token,
    int id,
    String identificacao,
    DateTime data, {
    int primeiraQuestao = 1,
    String? tipoDivisao,
    Map<String, dynamic>? dadosDivisao,
  }) async {
    final resposta = await cliente.patch(
      Uri.parse('$enderecoDaApi/simulados/$id'),
      headers: {
        'Authorization': 'Bearer $token',
        'Content-Type': 'application/json',
      },
      body: jsonEncode({
        'identificacao': identificacao,
        'data_aplicacao': dataParaApi(data),
        'primeira_questao': primeiraQuestao,
        'tipo_divisao': tipoDivisao,
        'dados_divisao': dadosDivisao,
      }),
    );
    if (resposta.statusCode != 200) {
      throw RecusaDaApi(resposta.statusCode, fraseDaApi(resposta.body));
    }
    return Simulado.fromJson(jsonDecode(resposta.body));
  }

  // DELETE /simulados/{id}: a API responde 204, sem corpo nenhum. No banco é um
  // soft delete (ativo = false), mas para o app o simulado sumiu.
  Future<void> excluir(String token, int id) async {
    final resposta = await cliente.delete(
      Uri.parse('$enderecoDaApi/simulados/$id'),
      headers: {'Authorization': 'Bearer $token'},
    );
    if (resposta.statusCode != 204) {
      throw RecusaDaApi(resposta.statusCode, fraseDaApi(resposta.body));
    }
  }
}
