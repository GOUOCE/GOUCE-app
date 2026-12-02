import React, { useState } from 'react';
import { StyleSheet, TextInput, View } from 'react-native';
import { Text } from 'react-native-paper';

interface CampoTextoAvisoProps {
  label: string;
  value: string;
  onChangeText: (texto: string) => void;
  /** Mensagem de erro de validação (destaca o campo em vermelho). */
  erro?: string;
  /** Limite de caracteres: o texto que passa dele é cortado e o campo avisa (nunca em silêncio). */
  limite: number;
  /** Mensagem mostrada quando o texto digitado ou colado passou do limite e foi cortado. */
  mensagemLimite: string;
  /** Altura fixa do campo; o texto rola por dentro dela. */
  altura: number;
  /** Falso no título: a tecla Enter não cria linha nova (vira espaço). */
  permitirQuebraDeLinha?: boolean;
  testID?: string;
  erroTestID?: string;
}

/**
 * Campo de texto multilinha do formulário de avisos. É um TextInput comum dentro de uma caixa
 * de altura fixa, para o texto longo rolar por dentro e nunca vazar para fora do campo.
 */
export function CampoTextoAviso({
  label,
  value,
  onChangeText,
  erro,
  limite,
  mensagemLimite,
  altura,
  permitirQuebraDeLinha = true,
  testID,
  erroTestID,
}: CampoTextoAvisoProps) {
  const [focado, setFocado] = useState(false);
  const [cortou, setCortou] = useState(false);

  const alterar = (bruto: string) => {
    const texto = permitirQuebraDeLinha ? bruto : bruto.replace(/\r?\n/g, ' ');
    if (texto.length > limite) {
      setCortou(true);
      onChangeText(texto.slice(0, limite));
      return;
    }
    setCortou(false);
    onChangeText(texto);
  };

  const mensagem = erro || (cortou ? mensagemLimite : '');
  const noLimite = value.length >= limite;

  return (
    <View style={styles.campo}>
      <Text style={[styles.rotulo, !!erro && styles.rotuloErro]}>{label}</Text>
      <View
        style={[
          styles.caixa,
          { height: altura },
          focado && styles.caixaFocada,
          !!erro && styles.caixaErro,
        ]}
      >
        <TextInput
          testID={testID}
          value={value}
          onChangeText={alterar}
          onFocus={() => setFocado(true)}
          onBlur={() => setFocado(false)}
          multiline
          scrollEnabled
          textAlignVertical="top"
          accessibilityLabel={label}
          placeholderTextColor="#74777F"
          style={styles.texto}
        />
      </View>
      <View style={styles.rodape}>
        <Text style={styles.mensagem} testID={erroTestID}>
          {mensagem}
        </Text>
        <Text style={[styles.contador, noLimite && styles.contadorNoLimite]}>
          {value.length}/{limite}
        </Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  campo: { marginBottom: 12 },
  rotulo: { fontSize: 14, color: '#44474E', marginBottom: 6, fontWeight: '500' },
  rotuloErro: { color: '#B00020' },
  caixa: {
    backgroundColor: '#FFFFFF',
    borderWidth: 1,
    borderColor: '#74777F',
    borderRadius: 8,
    overflow: 'hidden',
  },
  caixaFocada: { borderColor: '#3e5f90', borderWidth: 2 },
  caixaErro: { borderColor: '#B00020', borderWidth: 2 },
  texto: {
    flex: 1,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontSize: 16,
    lineHeight: 22,
    color: '#191C20',
    // tira o contorno padrão do navegador; a borda da caixa já mostra o foco
    ...({ outlineStyle: 'none' } as object),
  },
  rodape: { flexDirection: 'row', justifyContent: 'space-between', marginTop: 4, gap: 8 },
  mensagem: { flex: 1, color: '#B00020', fontSize: 12 },
  contador: { color: '#74777F', fontSize: 12 },
  contadorNoLimite: { color: '#B26A00', fontWeight: 'bold' },
});
