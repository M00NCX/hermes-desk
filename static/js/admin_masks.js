// Essa função é para resolver o problema do CNPJ e do telefone, usei na página de admin e nas outras que usam input de texto
function apenasDigitos(valor) {
  return (valor || "").replace(/\D/g, "");
}

function mascaraCnpj(valor) {
  const digitos = apenasDigitos(valor).slice(0, 14);
  if (digitos.length <= 2) return digitos;
  if (digitos.length <= 5) return digitos.slice(0, 2) + "." + digitos.slice(2);
  if (digitos.length <= 8) return digitos.slice(0, 2) + "." + digitos.slice(2, 5) + "." + digitos.slice(5);
  if (digitos.length <= 12) return digitos.slice(0, 2) + "." + digitos.slice(2, 5) + "." + digitos.slice(5, 8) + "/" + digitos.slice(8);
  return digitos.slice(0, 2) + "." + digitos.slice(2, 5) + "." + digitos.slice(5, 8) + "/" + digitos.slice(8, 12) + "-" + digitos.slice(12);
}

function mascaraTelefone(valor) {
  const digitos = apenasDigitos(valor).slice(0, 11);
  if (digitos.length <= 2) return digitos;
  if (digitos.length <= 6) return "(" + digitos.slice(0, 2) + ") " + digitos.slice(2);
  if (digitos.length <= 10) return "(" + digitos.slice(0, 2) + ") " + digitos.slice(2, 6) + "-" + digitos.slice(6);
  return "(" + digitos.slice(0, 2) + ") " + digitos.slice(2, 7) + "-" + digitos.slice(7);
}

function aplicarMascara(input, formatador) {
  if (!input) return;

  input.addEventListener("input", function () {
    input.value = formatador(input.value);
  });

  input.value = formatador(input.value);
}

document.addEventListener("DOMContentLoaded", function () {
  aplicarMascara(document.getElementById("id_cnpj"), mascaraCnpj);
  aplicarMascara(document.getElementById("id_telefone"), mascaraTelefone);
});
