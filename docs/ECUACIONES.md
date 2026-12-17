# Ecuaciones (4) a (18) del T1

Transcritas de las imágenes del docx. En el T1 corregido conviene escribirlas como ecuaciones de Word: Insertar > Ecuación > LaTeX, pegar el contenido entre `$$` y convertir.

**(4)** Función de decisión
$$A:\ U\times R\times \mathrm{Acc}\times C \longrightarrow \{0,1\},\qquad q=(u,r,a,c)$$

**(5)** Solicitudes legítimas y no autorizadas
$$Q^{+}=\{q:\ \Pi^{*}(q)=1\},\qquad Q^{-}=\{q:\ \Pi^{*}(q)=0\}$$

**(6)** Decisión RBAC
$$A_{\mathrm{RBAC}}(u,r,a)=\mathbf{1}\left[\exists\,\rho\in \mathrm{roles}(u):\ (a,\mathrm{type}(r))\in \mathrm{PA}(\rho)\right]$$

**(7)** Decisión híbrida
$$A(u,r,a,c)=\Lambda(u,c)\cdot F(u,r,a)\cdot \pi^{+}(q)\cdot\left(1-\pi^{-}(q)\right)$$

**(8)** Efectividad de bloqueo y tasa de legítimas autorizadas
$$E=\frac{\text{accesos no autorizados bloqueados}}{\text{accesos no autorizados evaluados}}=\frac{d}{c+d},\qquad L=\frac{a}{a+b}$$

**(9)** Falsa aceptación y falso rechazo
$$\mathrm{FAR}=1-E=\frac{c}{c+d},\qquad \mathrm{FRR}=1-L=\frac{b}{a+b}$$

**(10)** Exactitud balanceada e índice de Youden
$$\mathrm{BA}=\frac{E+L}{2},\qquad J=E+L-1$$

**(11)** Precisión del bloqueo y F1
$$\mathrm{Prec}_{\mathrm{bloq}}=\frac{d}{b+d},\qquad F_1=\frac{2\,\mathrm{Prec}_{\mathrm{bloq}}\,E}{\mathrm{Prec}_{\mathrm{bloq}}+E}$$

**(12)** Efectividad ponderada
$$E_w=\frac{\sum_{q\in Q^{-}} w(q)\,(1-A(q))}{\sum_{q\in Q^{-}} w(q)}$$

**(13)** Exposición residual
$$X=\sum_{q\in Q^{-}} w(q)\,A(q)=W\,(1-E_w),\qquad W=\sum_{q\in Q^{-}} w(q)$$

**(14)** Centro y semiancho del intervalo de Wilson
$$\tilde p=\frac{p_{\mathrm{obs}}+z^2/(2n)}{1+z^2/n},\qquad h=\frac{z}{1+z^2/n}\sqrt{\frac{p_{\mathrm{obs}}(1-p_{\mathrm{obs}})}{n}+\frac{z^2}{4n^2}}$$

**(15)** Intervalo de Wilson
$$\mathrm{IC}_{95\%}=\left[\tilde p-h,\ \tilde p+h\right]$$

**(16)** Tamaño de muestra con cero fallos
$$(1-p)^n\le\alpha\ \Longrightarrow\ n\ge\frac{\ln\alpha}{\ln(1-p)}\approx\frac{3}{p}\quad(\alpha=0{,}05)$$

**(17)** McNemar con corrección de continuidad
$$\chi^2=\frac{(|n_{01}-n_{10}|-1)^2}{n_{01}+n_{10}}\sim\chi^2_1$$

**(18)** Enumeración de identificadores
$$p_{\mathrm{hit}}=\frac{N}{|I|},\qquad \mathrm{E}[T]=\frac{1}{p_{\mathrm{hit}}}$$

## Comprobación
- Las fórmulas reproducen los números del T1: para RBAC, E = 4/11 ≈ 0,364, BA ≈ 0,682, J ≈ 0,364 y F1 ≈ 0,533; la Tabla 13 (59, 299, 2995 y 29 956); p_hit ≈ 1,88 × 10⁻²⁸.
- **Por corregir en el T1:** `a` y `c` son acción y contexto en (4) a (7), pero conteos en (8), (9) y (11). Renombrar los conteos, por ejemplo: LP y LD (legítimas permitidas y denegadas), NP y ND (no autorizadas permitidas y denegadas).
