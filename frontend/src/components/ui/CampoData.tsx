import React, { useMemo, useState } from 'react';
import { Modal, ScrollView, StyleSheet, TouchableOpacity, View } from 'react-native';
import { Surface, Text } from 'react-native-paper';
import { Calendar, ChevronDown, ChevronLeft, ChevronRight } from 'lucide-react-native';

import { formatarDataBr } from '@/utils/formatarData';

const MESES = [
  'janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho',
  'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro',
];
const DIAS_SEMANA = ['Dom', 'Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sáb'];

interface CampoDataProps {
  label: string;
  /** DD/MM/YYYY ou vazio. */
  value: string;
  onChange: (data: string) => void;
  erro?: string;
}

function paraDate(valor: string): Date | undefined {
  const m = valor.match(/^(\d{2})\/(\d{2})\/(\d{4})$/);
  if (!m) return undefined;
  const data = new Date(Number(m[3]), Number(m[2]) - 1, Number(m[1]));
  return Number.isNaN(data.getTime()) ? undefined : data;
}

/**
 * Data escolhida numa janela (mesmo visual dos campos de seleção do sistema): o administrador
 * navega pelos meses e toca no dia. Não há digitação, então não existe data fora do formato.
 */
export function CampoData({ label, value, onChange, erro }: CampoDataProps) {
  const [aberto, setAberto] = useState(false);
  const selecionada = paraDate(value);
  const [mes, setMes] = useState(() => {
    const base = selecionada ?? new Date();
    return new Date(base.getFullYear(), base.getMonth(), 1);
  });

  const dias = useMemo(() => {
    const total = new Date(mes.getFullYear(), mes.getMonth() + 1, 0).getDate();
    return Array.from({ length: total }, (_, i) => new Date(mes.getFullYear(), mes.getMonth(), i + 1));
  }, [mes]);

  const abrir = () => {
    const base = selecionada ?? new Date();
    setMes(new Date(base.getFullYear(), base.getMonth(), 1));
    setAberto(true);
  };
  const trocarMes = (delta: number) => setMes((atual) => new Date(atual.getFullYear(), atual.getMonth() + delta, 1));

  return (
    <View>
      <Text variant="labelMedium" style={styles.rotulo}>{label}</Text>
      <TouchableOpacity
        style={[styles.selectBox, erro ? styles.selectBoxErro : null]}
        onPress={abrir}
        accessibilityLabel={`Escolher ${label.replace(/\s*\*$/, '')}`}
        testID={`campo-data-${label.replace(/\W+/g, '').toLowerCase()}`}
      >
        <View style={styles.selectEsquerda}>
          <Calendar size={18} color="#191C20" />
          <Text style={[styles.selectTexto, !value && styles.placeholder]} numberOfLines={1}>
            {value || 'Selecionar'}
          </Text>
        </View>
        <ChevronDown size={20} color="#666" />
      </TouchableOpacity>
      {erro ? <Text style={styles.erro}>{erro}</Text> : null}

      <Modal visible={aberto} transparent animationType="fade" onRequestClose={() => setAberto(false)}>
        <TouchableOpacity style={styles.overlay} activeOpacity={1} onPress={() => setAberto(false)}>
          <Surface style={styles.conteudo} elevation={4} onStartShouldSetResponder={() => true}>
            <Text variant="titleMedium" style={styles.titulo}>{label.replace(/\s*\*$/, '')}</Text>
            <View style={styles.cabecalhoMes}>
              <TouchableOpacity onPress={() => trocarMes(-1)} style={styles.seta} accessibilityLabel="Mês anterior">
                <ChevronLeft size={22} color="#3E5F90" />
              </TouchableOpacity>
              <Text style={styles.mesTexto}>{MESES[mes.getMonth()]} de {mes.getFullYear()}</Text>
              <TouchableOpacity onPress={() => trocarMes(1)} style={styles.seta} accessibilityLabel="Próximo mês">
                <ChevronRight size={22} color="#3E5F90" />
              </TouchableOpacity>
            </View>
            <ScrollView style={styles.lista} showsVerticalScrollIndicator={false}>
              {dias.map((dia) => {
                const marcado =
                  selecionada &&
                  dia.getFullYear() === selecionada.getFullYear() &&
                  dia.getMonth() === selecionada.getMonth() &&
                  dia.getDate() === selecionada.getDate();
                return (
                  <TouchableOpacity
                    key={dia.getDate()}
                    style={[styles.linhaDia, marcado ? styles.linhaMarcada : null]}
                    onPress={() => {
                      onChange(formatarDataBr(dia));
                      setAberto(false);
                    }}
                  >
                    <Text style={[styles.diaTexto, marcado ? styles.diaMarcado : null]}>
                      {DIAS_SEMANA[dia.getDay()]}, {formatarDataBr(dia)}
                    </Text>
                  </TouchableOpacity>
                );
              })}
            </ScrollView>
          </Surface>
        </TouchableOpacity>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  rotulo: { color: '#43474E', marginBottom: 6 },
  selectBox: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 12,
    paddingVertical: 14,
    backgroundColor: '#FFF',
    borderWidth: 1,
    borderColor: '#74777F',
    borderRadius: 8,
  },
  selectBoxErro: { borderColor: '#BA1A1A' },
  selectEsquerda: { flexDirection: 'row', alignItems: 'center', gap: 8, flex: 1 },
  selectTexto: { fontSize: 15, color: '#191C20' },
  placeholder: { color: '#74777F' },
  erro: { color: '#BA1A1A', fontSize: 12, fontWeight: 'bold', marginTop: 4 },
  overlay: { flex: 1, backgroundColor: 'rgba(0,0,0,0.5)', justifyContent: 'center', paddingHorizontal: 32 },
  conteudo: { backgroundColor: '#FFF', borderRadius: 16, padding: 20, maxHeight: '80%' },
  titulo: { fontWeight: 'bold', color: '#191C20', marginBottom: 12 },
  cabecalhoMes: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 8 },
  seta: { padding: 6 },
  mesTexto: { fontSize: 16, fontWeight: '600', color: '#191C20', textTransform: 'capitalize' },
  lista: { flexGrow: 0 },
  linhaDia: { paddingVertical: 12, paddingHorizontal: 8, borderBottomWidth: 1, borderBottomColor: '#E0E2EC' },
  linhaMarcada: { backgroundColor: '#DCE3F9', borderRadius: 8 },
  diaTexto: { fontSize: 15, color: '#191C20' },
  diaMarcado: { fontWeight: 'bold', color: '#3E5F90' },
});
