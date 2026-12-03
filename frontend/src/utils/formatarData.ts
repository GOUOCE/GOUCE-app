// A API guarda a data de nascimento como número AAAAMMDD (ex.: 20050621) ou devolve ISO (2005-06-21).
export function formatarDataNascimento(valor: string | number | undefined | null): string {
  if (valor === undefined || valor === null || valor === '') return '';
  const texto = String(valor);
  const iso = texto.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (iso) return `${iso[3]}/${iso[2]}/${iso[1]}`;
  if (/^\d{8}$/.test(texto)) return `${texto.slice(6, 8)}/${texto.slice(4, 6)}/${texto.slice(0, 4)}`;
  return texto;
}

const FORTALEZA_UTC_OFFSET_MS = -3 * 60 * 60 * 1000; // sem horário de verão

/**
 * Data e hora de um aviso no horário de Fortaleza (UTC-3), como "02/12/2026 às 10:30".
 * A API devolve a data em UTC; sem o ajuste, avisos publicados à noite apareciam no dia seguinte.
 */
export function formatarDataHoraAviso(valor: string | undefined | null): string {
  if (!valor) return '';
  const instante = new Date(valor);
  if (Number.isNaN(instante.getTime())) return '';
  const local = new Date(instante.getTime() + FORTALEZA_UTC_OFFSET_MS);
  const dois = (n: number) => String(n).padStart(2, '0');
  return (
    `${dois(local.getUTCDate())}/${dois(local.getUTCMonth() + 1)}/${local.getUTCFullYear()}` +
    ` às ${dois(local.getUTCHours())}:${dois(local.getUTCMinutes())}`
  );
}

/** Date local -> DD/MM/YYYY. */
export function formatarDataBr(data: Date): string {
  const dia = String(data.getDate()).padStart(2, '0');
  const mes = String(data.getMonth() + 1).padStart(2, '0');
  return `${dia}/${mes}/${data.getFullYear()}`;
}
