import React from 'react';
import { StyleSheet, TouchableOpacity, View } from 'react-native';
import { Text } from 'react-native-paper';
import { Pencil, Trash2 } from 'lucide-react-native';

import { AvisoItem } from '@/services/avisoService';
import { formatarDataHoraAviso } from '@/utils/formatarData';

interface CardAvisoProps {
  aviso: AvisoItem;
  /** Só o administrador vê as ações de editar e inativar (RN-006). */
  onEditar?: (aviso: AvisoItem) => void;
  onInativar?: (aviso: AvisoItem) => void;
}

export function CardAviso({ aviso, onEditar, onInativar }: CardAvisoProps) {
  const temAcoes = Boolean(onEditar || onInativar);

  return (
    <View style={styles.card} testID={`aviso-card-${aviso.id}`}>
      <View style={styles.cabecalho}>
        <Text variant="titleMedium" style={styles.titulo}>
          {aviso.titulo}
        </Text>
        {temAcoes && (
          <View style={styles.acoes}>
            {onEditar && (
              <TouchableOpacity
                testID={`aviso-editar-${aviso.id}`}
                accessibilityRole="button"
                accessibilityLabel={`Editar aviso ${aviso.titulo}`}
                onPress={() => onEditar(aviso)}
                style={styles.botaoIcone}
              >
                <Pencil size={20} color="#333" />
              </TouchableOpacity>
            )}
            {onInativar && (
              <TouchableOpacity
                testID={`aviso-inativar-${aviso.id}`}
                accessibilityRole="button"
                accessibilityLabel={`Inativar aviso ${aviso.titulo}`}
                onPress={() => onInativar(aviso)}
                style={styles.botaoIcone}
              >
                <Trash2 size={20} color="#B00020" />
              </TouchableOpacity>
            )}
          </View>
        )}
      </View>

      {/* Texto puro: tags e aspas aparecem como foram digitadas, nunca são interpretadas. */}
      <Text variant="bodyMedium" style={styles.descricao}>
        {aviso.descricao}
      </Text>

      <Text variant="bodySmall" style={styles.data}>
        Publicado em {formatarDataHoraAviso(aviso.dataCriacao)}
        {aviso.dataAtualizacao ? ` · Editado em ${formatarDataHoraAviso(aviso.dataAtualizacao)}` : ''}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderColor: '#E0E2EC',
  },
  cabecalho: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 8,
  },
  titulo: {
    flex: 1,
    fontWeight: 'bold',
    color: '#191C20',
  },
  acoes: {
    flexDirection: 'row',
    gap: 4,
  },
  botaoIcone: {
    padding: 6,
  },
  descricao: {
    color: '#44474E',
    marginTop: 8,
  },
  data: {
    color: '#74777F',
    marginTop: 12,
  },
});
