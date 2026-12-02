import { useEffect, useRef } from 'react';
import { AppState } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { notificacaoService } from '../services/notificacaoService';
import {
  configurarExibicao,
  mostrarAlerta,
  obterTokenPush,
  ouvirToques,
  pedirPermissao,
  situacaoPermissao,
  toqueQueAbriuOApp,
} from '../services/pushNotificacoes';
import { guardarTokenPush } from '../services/registroPush';
import {
  aindaVale,
  DadosNotificacao,
  dadosDoItem,
  DestinoNotificacao,
  destinoDaNotificacao,
  maiorId,
  maisAntigoPrimeiro,
} from '../utils/notificacoes';

export const INTERVALO_CONSULTA_MS = 8000;
const chaveCursor = (usuarioId: string) => `@GOUOCE:notificacoes-cursor:${usuarioId}`;

interface Opcoes {
  /** Aluno logado, aprovado e com vínculo válido; sem ele nada é pedido nem registrado. */
  usuarioId: string | undefined;
  /** Abre a tela que a notificação indica. */
  abrir: (destino: DestinoNotificacao) => void;
}

/**
 * Notificações do aluno (HU-024).
 *
 * - Pede a permissão uma vez, depois do login, e registra o aparelho na API para o push (FCM ou
 *   APNs); com a permissão negada não exibe nada e o aluno vê os avisos ao abrir o Mural (FA-002).
 * - Sem push (navegador, simulador, Expo Go no Android), consulta a API a cada poucos segundos e
 *   mostra o alerta local, sem repetir um evento já mostrado.
 * - O toque numa notificação abre o Mural de Avisos ou a Consulta de Alocação do dia.
 */
export function useNotificacoesAluno({ usuarioId, abrir }: Opcoes) {
  const abrirRef = useRef(abrir);
  useEffect(() => {
    abrirRef.current = abrir;
  }, [abrir]);

  useEffect(() => {
    if (!usuarioId) return;
    let ativo = true;
    let intervalo: ReturnType<typeof setInterval> | null = null;
    let assinaturaAppState: { remove: () => void } | null = null;
    let consultando = false;

    const tratarToque = (dados: DadosNotificacao) => {
      const destino = destinoDaNotificacao(dados);
      if (destino && ativo) abrirRef.current(destino);
    };
    const pararToques = ouvirToques(tratarToque);

    const iniciarConsulta = async () => {
      let cursor: number | null = null;
      const guardado = await AsyncStorage.getItem(chaveCursor(usuarioId));
      if (guardado !== null && !Number.isNaN(Number(guardado))) cursor = Number(guardado);

      const consultar = async () => {
        if (consultando || !ativo) return;
        consultando = true;
        try {
          const itens = await notificacaoService.listarNovas(cursor, 50);
          if (!ativo) return;
          if (cursor === null) {
            // Primeira vez neste aparelho: marca o que já existe, sem alertar sobre o passado.
            cursor = maiorId(itens, 0);
          } else {
            for (const item of maisAntigoPrimeiro(itens)) {
              if (aindaVale(item)) {
                await mostrarAlerta({ titulo: item.titulo, mensagem: item.mensagem, dados: dadosDoItem(item) });
              }
            }
            cursor = maiorId(itens, cursor);
          }
          await AsyncStorage.setItem(chaveCursor(usuarioId), String(cursor ?? 0));
        } catch {
          // Sem rede ou sessão renovando: tenta de novo na próxima volta.
        } finally {
          consultando = false;
        }
      };

      await consultar();
      if (!ativo) return;
      intervalo = setInterval(consultar, INTERVALO_CONSULTA_MS);
      // Ao voltar do segundo plano, busca na hora o que chegou enquanto o app dormia.
      assinaturaAppState = AppState.addEventListener('change', (estado) => {
        if (estado === 'active') void consultar();
      });
    };

    const iniciar = async () => {
      configurarExibicao();
      let permissao = await situacaoPermissao();
      if (permissao === 'nao_definida') permissao = await pedirPermissao();
      if (!ativo || permissao !== 'concedida') return;

      const aparelho = await obterTokenPush();
      if (aparelho && ativo) {
        try {
          await notificacaoService.registrarDispositivo(aparelho.token, aparelho.plataforma);
          guardarTokenPush(aparelho.token);
        } catch {
          await iniciarConsulta(); // não conseguiu registrar: a consulta cobre
        }
      } else {
        await iniciarConsulta();
      }

      // App aberto por uma notificação com ele fechado.
      const abertura = await toqueQueAbriuOApp();
      if (abertura) tratarToque(abertura);
    };

    void iniciar();

    return () => {
      ativo = false;
      pararToques();
      if (intervalo) clearInterval(intervalo);
      assinaturaAppState?.remove();
    };
  }, [usuarioId]);
}
