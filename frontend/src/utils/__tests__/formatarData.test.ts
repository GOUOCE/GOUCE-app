import { describe, it, expect } from '@jest/globals';
import { formatarDataNascimento } from '../formatarData';

describe('formatarDataNascimento', () => {
  it('converte o número AAAAMMDD guardado pela API em DD/MM/AAAA', () => {
    expect(formatarDataNascimento(20050621)).toBe('21/06/2005');
    expect(formatarDataNascimento('20050621')).toBe('21/06/2005');
  });

  it('converte a data no formato ISO', () => {
    expect(formatarDataNascimento('2005-06-21')).toBe('21/06/2005');
    expect(formatarDataNascimento('2005-06-21T00:00:00Z')).toBe('21/06/2005');
  });

  it('devolve vazio sem data e mantém valores que já não reconhece', () => {
    expect(formatarDataNascimento(null)).toBe('');
    expect(formatarDataNascimento(undefined)).toBe('');
    expect(formatarDataNascimento('21/06/2005')).toBe('21/06/2005');
  });
});

describe('formatarDataHoraAviso (HU-023)', () => {
  const { formatarDataHoraAviso } = jest.requireActual('../formatarData');

  it('mostra a data e a hora no horário de Fortaleza (UTC-3)', () => {
    expect(formatarDataHoraAviso('2026-12-02T13:10:32Z')).toBe('02/12/2026 às 10:10');
  });

  it('não adianta o dia para avisos publicados à noite', () => {
    // 23h30 em Fortaleza já é 02h30 do dia seguinte em UTC
    expect(formatarDataHoraAviso('2026-12-03T02:30:00Z')).toBe('02/12/2026 às 23:30');
  });

  it('volta ao dia anterior na virada do ano e devolve vazio para valor inválido', () => {
    expect(formatarDataHoraAviso('2027-01-01T01:00:00Z')).toBe('31/12/2026 às 22:00');
    expect(formatarDataHoraAviso('')).toBe('');
    expect(formatarDataHoraAviso('não é data')).toBe('');
    expect(formatarDataHoraAviso(null)).toBe('');
  });
});
