import { describe, expect, it } from '@jest/globals';
import { formatarDataBr } from '../formatarData';

describe('formatarDataBr', () => {
  it('formata um Date local como DD/MM/YYYY', () => {
    expect(formatarDataBr(new Date(2026, 0, 5))).toBe('05/01/2026');
    expect(formatarDataBr(new Date(2026, 11, 31))).toBe('31/12/2026');
  });
});
