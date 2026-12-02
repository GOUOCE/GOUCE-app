import { useRouter } from 'expo-router';
import { useAuth } from '@contexts/AuthContext';

import { useNotificacoesAluno } from '../../hooks/useNotificacoesAluno';

const SEM_NOTIFICACAO = ['pendente', 'rejeitado', 'expirado'];

/** Ativa as notificações do aluno (HU-024) enquanto ele está na área do aluno. Não desenha nada. */
export function MonitorNotificacoesAluno() {
  const router = useRouter();
  const { user } = useAuth();
  // Só quem está com cadastro aprovado e vínculo válido recebe (decisão 6 do PO).
  const recebe = user?.role === 'ALUNO' && !SEM_NOTIFICACAO.includes((user.status || '').toLowerCase());

  useNotificacoesAluno({
    usuarioId: recebe ? user.id : undefined,
    abrir: (destino) => {
      // `navigate` volta para a aba se ela já está na pilha; a Consulta de Alocação abre por cima.
      if (destino.params) router.push({ pathname: destino.pathname, params: destino.params } as any);
      else router.navigate(destino.pathname as any);
    },
  });

  return null;
}
