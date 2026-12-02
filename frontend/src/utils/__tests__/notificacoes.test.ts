import { describe, expect, it } from '@jest/globals';

import type { NotificacaoItem } from '../../services/notificacaoService';
import {
  aindaVale,
  dadosDoItem,
  destinoDaNotificacao,
  IDADE_MAXIMA_ALERTA_MS,
  maiorId,
  maisAntigoPrimeiro,
} from '../notificacoes';

const item = (id: number, extra: Partial<NotificacaoItem> = {}): NotificacaoItem => ({
  id,
  tipo: 'aviso',
  titulo: `Aviso ${id}`,
  mensagem: 'Texto',
  avisoId: id,
  dataReferencia: null,
  dataCriacao: '2026-12-02T13:00:00Z',
  ...extra,
});

describe('destinoDaNotificacao (HU-024, AC-03)', () => {
  it('notificação de aviso abre o Mural de Avisos', () => {
    expect(destinoDaNotificacao({ tipo: 'aviso', aviso_id: 7 })).toEqual({ pathname: '/(aluno)/(tabs)/avisos' });
  });

  it('mudança de rota ou de ônibus abre a Consulta de Alocação do dia', () => {
    expect(destinoDaNotificacao({ tipo: 'realocacao', data: '2026-11-17' })).toEqual({
      pathname: '/(aluno)/agendamento-detalhes',
      params: { dataIso: '2026-11-17' },
    });
  });

  it('realocação sem um dia válido cai na Agenda, em vez de abrir uma tela vazia', () => {
    expect(destinoDaNotificacao({ tipo: 'realocacao' })).toEqual({ pathname: '/(aluno)/(tabs)/agenda' });
    expect(destinoDaNotificacao({ tipo: 'realocacao', data: '17/11/2026' })).toEqual({
      pathname: '/(aluno)/(tabs)/agenda',
    });
  });

  it('tipo desconhecido ou sem dados não navega', () => {
    expect(destinoDaNotificacao({ tipo: 'outro' })).toBeNull();
    expect(destinoDaNotificacao({})).toBeNull();
    expect(destinoDaNotificacao(null)).toBeNull();
    expect(destinoDaNotificacao(undefined)).toBeNull();
  });
});

describe('apoio da consulta de notificações', () => {
  it('monta os dados do toque a partir do evento da API', () => {
    expect(dadosDoItem(item(5, { tipo: 'realocacao', avisoId: null, dataReferencia: '2026-11-17' }))).toEqual({
      tipo: 'realocacao',
      aviso_id: null,
      data: '2026-11-17',
      notificacao_id: 5,
    });
  });

  it('acha o maior id e mantém o atual quando a lista é vazia', () => {
    expect(maiorId([item(3), item(9), item(4)])).toBe(9);
    expect(maiorId([], 12)).toBe(12);
    expect(maiorId([], null)).toBeNull();
    expect(maiorId([item(3)], 10)).toBe(10);
  });

  it('ordena do mais antigo ao mais novo sem alterar a lista original', () => {
    const original = [item(9), item(4), item(7)];
    expect(maisAntigoPrimeiro(original).map((i) => i.id)).toEqual([4, 7, 9]);
    expect(original.map((i) => i.id)).toEqual([9, 4, 7]);
  });

  it('não alerta sobre notificação com mais de 24 horas', () => {
    const agora = Date.parse('2026-12-03T13:00:00Z');
    expect(aindaVale(item(1, { dataCriacao: new Date(agora - IDADE_MAXIMA_ALERTA_MS).toISOString() }), agora)).toBe(true);
    expect(aindaVale(item(1, { dataCriacao: new Date(agora - IDADE_MAXIMA_ALERTA_MS - 1000).toISOString() }), agora)).toBe(false);
    expect(aindaVale(item(1, { dataCriacao: 'sem data' }), agora)).toBe(true);
  });
});
