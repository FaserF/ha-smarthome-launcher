// ../../repo-template/frontend-template/node_modules/@lit/reactive-element/css-tag.js
var e = globalThis, t = e.ShadowRoot && (e.ShadyCSS === void 0 || e.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, n = Symbol(), r = /* @__PURE__ */ new WeakMap(), i = class {
	constructor(e, t, r) {
		if (this._$cssResult$ = !0, r !== n) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, n = this.t;
		if (t && e === void 0) {
			let t = n !== void 0 && n.length === 1;
			t && (e = r.get(n)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), t && r.set(n, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, a = (e) => new i(typeof e == "string" ? e : e + "", void 0, n), o = (e, ...t) => new i(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, n), s = (n, r) => {
	if (t) n.adoptedStyleSheets = r.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let t of r) {
		let r = document.createElement("style"), i = e.litNonce;
		i !== void 0 && r.setAttribute("nonce", i), r.textContent = t.cssText, n.appendChild(r);
	}
}, c = t ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return a(t);
})(e) : e, { is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: f, getOwnPropertySymbols: p, getPrototypeOf: m } = Object, h = globalThis, g = h.trustedTypes, _ = g ? g.emptyScript : "", v = h.reactiveElementPolyfillSupport, y = (e, t) => e, b = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? _ : null;
				break;
			case Object:
			case Array: e = e == null ? e : JSON.stringify(e);
		}
		return e;
	},
	fromAttribute(e, t) {
		let n = e;
		switch (t) {
			case Boolean:
				n = e !== null;
				break;
			case Number:
				n = e === null ? null : Number(e);
				break;
			case Object:
			case Array: try {
				n = JSON.parse(e);
			} catch {
				n = null;
			}
		}
		return n;
	}
}, x = (e, t) => !l(e, t), S = {
	attribute: !0,
	type: String,
	converter: b,
	reflect: !1,
	useDefault: !1,
	hasChanged: x
};
Symbol.metadata ??= Symbol("metadata"), h.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var C = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = S) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && u(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = d(this.prototype, e) ?? {
			get() {
				return this[t];
			},
			set(e) {
				this[t] = e;
			}
		};
		return {
			get: r,
			set(t) {
				let a = r?.call(this);
				i?.call(this, t), this.requestUpdate(e, a, n);
			},
			configurable: !0,
			enumerable: !0
		};
	}
	static getPropertyOptions(e) {
		return this.elementProperties.get(e) ?? S;
	}
	static _$Ei() {
		if (this.hasOwnProperty(y("elementProperties"))) return;
		let e = m(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(y("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(y("properties"))) {
			let e = this.properties, t = [...f(e), ...p(e)];
			for (let n of t) this.createProperty(n, e[n]);
		}
		let e = this[Symbol.metadata];
		if (e !== null) {
			let t = litPropertyMetadata.get(e);
			if (t !== void 0) for (let [e, n] of t) this.elementProperties.set(e, n);
		}
		this._$Eh = /* @__PURE__ */ new Map();
		for (let [e, t] of this.elementProperties) {
			let n = this._$Eu(e, t);
			n !== void 0 && this._$Eh.set(n, e);
		}
		this.elementStyles = this.finalizeStyles(this.styles);
	}
	static finalizeStyles(e) {
		let t = [];
		if (Array.isArray(e)) {
			let n = new Set(e.flat(1 / 0).reverse());
			for (let e of n) t.unshift(c(e));
		} else e !== void 0 && t.push(c(e));
		return t;
	}
	static _$Eu(e, t) {
		let n = t.attribute;
		return !1 === n ? void 0 : typeof n == "string" ? n : typeof e == "string" ? e.toLowerCase() : void 0;
	}
	constructor() {
		super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
	}
	_$Ev() {
		this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
	}
	addController(e) {
		(this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
	}
	removeController(e) {
		this._$EO?.delete(e);
	}
	_$E_() {
		let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
		for (let n of t.keys()) this.hasOwnProperty(n) && (e.set(n, this[n]), delete this[n]);
		e.size > 0 && (this._$Ep = e);
	}
	createRenderRoot() {
		let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
		return s(e, this.constructor.elementStyles), e;
	}
	connectedCallback() {
		this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
	}
	enableUpdating(e) {}
	disconnectedCallback() {
		this._$EO?.forEach((e) => e.hostDisconnected?.());
	}
	attributeChangedCallback(e, t, n) {
		this._$AK(e, n);
	}
	_$ET(e, t) {
		let n = this.constructor.elementProperties.get(e), r = this.constructor._$Eu(e, n);
		if (r !== void 0 && !0 === n.reflect) {
			let i = (n.converter?.toAttribute === void 0 ? b : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? b : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? x)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
			this.C(e, t, n);
		}
		!1 === this.isUpdatePending && (this._$ES = this._$EP());
	}
	C(e, t, { useDefault: n, reflect: r, wrapped: i }, a) {
		n && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, a ?? t ?? this[e]), !0 !== i || a !== void 0) || (this._$AL.has(e) || (this.hasUpdated || n || (t = void 0), this._$AL.set(e, t)), !0 === r && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
	}
	async _$EP() {
		this.isUpdatePending = !0;
		try {
			await this._$ES;
		} catch (e) {
			Promise.reject(e);
		}
		let e = this.scheduleUpdate();
		return e != null && await e, !this.isUpdatePending;
	}
	scheduleUpdate() {
		return this.performUpdate();
	}
	performUpdate() {
		if (!this.isUpdatePending) return;
		if (!this.hasUpdated) {
			if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
				for (let [e, t] of this._$Ep) this[e] = t;
				this._$Ep = void 0;
			}
			let e = this.constructor.elementProperties;
			if (e.size > 0) for (let [t, n] of e) {
				let { wrapped: e } = n, r = this[t];
				!0 !== e || this._$AL.has(t) || r === void 0 || this.C(t, void 0, n, r);
			}
		}
		let e = !1, t = this._$AL;
		try {
			(e = this.shouldUpdate(t)) ? (this.willUpdate(t), this._$EO?.forEach((e) => e.hostUpdate?.()), this.update(t)) : this._$EM();
		} catch (t) {
			throw e = !1, this._$EM(), t;
		}
		e && this._$AE(t);
	}
	willUpdate(e) {}
	_$AE(e) {
		this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
	}
	_$EM() {
		this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
	}
	get updateComplete() {
		return this.getUpdateComplete();
	}
	getUpdateComplete() {
		return this._$ES;
	}
	shouldUpdate(e) {
		return !0;
	}
	update(e) {
		this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
	}
	updated(e) {}
	firstUpdated(e) {}
};
C.elementStyles = [], C.shadowRootOptions = { mode: "open" }, C[y("elementProperties")] = /* @__PURE__ */ new Map(), C[y("finalized")] = /* @__PURE__ */ new Map(), v?.({ ReactiveElement: C }), (h.reactiveElementVersions ??= []).push("2.1.2");
// ../../repo-template/frontend-template/node_modules/lit-html/lit-html.js
var w = globalThis, T = (e) => e, E = w.trustedTypes, D = E ? E.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, O = "$lit$", k = `lit$${Math.random().toFixed(9).slice(2)}$`, ee = "?" + k, te = `<${ee}>`, A = document, j = () => A.createComment(""), M = (e) => e === null || typeof e != "object" && typeof e != "function", ne = Array.isArray, re = (e) => ne(e) || typeof e?.[Symbol.iterator] == "function", ie = "[ 	\n\f\r]", N = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, ae = /-->/g, oe = />/g, P = RegExp(`>|${ie}(?:([^\\s"'>=/]+)(${ie}*=${ie}*(?:[^ 	
\r"'\`<>=]|("|')|))|$)`, "g"), se = /'/g, ce = /"/g, le = /^(?:script|style|textarea|title)$/i, F = ((e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}))(1), I = Symbol.for("lit-noChange"), L = Symbol.for("lit-nothing"), ue = /* @__PURE__ */ new WeakMap(), R = A.createTreeWalker(A, 129);
function de(e, t) {
	if (!ne(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return D === void 0 ? t : D.createHTML(t);
}
var et = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = N;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, (c = o.exec(n)) !== null);) u = o.lastIndex, o === N ? c[1] === "!--" ? o = ae : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = P) : (le.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = P) : o = oe : o === P ? c[0] === ">" ? (o = i ?? N, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? P : c[3] === "\"" ? ce : se) : o === ce || o === se ? o = P : o === ae || o === oe ? o = N : (o = P, i = void 0);
		let d = o === P && e[t + 1].startsWith("/>") ? " " : "";
		a += o === N ? n + te : l >= 0 ? (r.push(s), n.slice(0, l) + O + n.slice(l) + k + d) : n + k + (l === -2 ? t : d);
	}
	return [de(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, tt = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = et(t, n);
		if (this.el = e.createElement(l, r), R.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = R.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(O)) {
					let t = u[o++], n = i.getAttribute(e).split(k), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? at : r[1] === "?" ? ot : r[1] === "@" ? st : it
					}), i.removeAttribute(e);
				} else e.startsWith(k) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (le.test(i.tagName)) {
					let e = i.textContent.split(k), t = e.length - 1;
					if (t > 0) {
						i.textContent = E ? E.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], j()), R.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], j());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === ee) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(k, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += k.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = A.createElement("template");
		return n.innerHTML = e, n;
	}
};
function z(e, t, n = e, r) {
	if (t === I) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = M(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e))._$AT(e, n, r), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = z(e, i._$AS(e, t.values), i, r)), t;
}
var nt = class {
	constructor(e, t) {
		this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
	}
	get parentNode() {
		return this._$AM.parentNode;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	u(e) {
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? A).importNode(t, !0);
		R.currentNode = r;
		let i = R.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new rt(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new ct(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = R.nextNode(), a++);
		}
		return R.currentNode = A, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, rt = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = L, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
	}
	get parentNode() {
		let e = this._$AA.parentNode, t = this._$AM;
		return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
	}
	get startNode() {
		return this._$AA;
	}
	get endNode() {
		return this._$AB;
	}
	_$AI(e, t = this) {
		e = z(this, e, t), M(e) ? e === L || e == null || e === "" ? (this._$AH !== L && this._$AR(), this._$AH = L) : e !== this._$AH && e !== I && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? re(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== L && M(this._$AH) ? this._$AA.nextSibling.data = e : this.T(A.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = tt.createElement(de(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new nt(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = ue.get(e.strings);
		return t === void 0 && ue.set(e.strings, t = new tt(e)), t;
	}
	k(t) {
		ne(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(j()), this.O(j()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = T(e).nextSibling;
			T(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, it = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = L, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = L;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = z(this, e, t, 0), (a = !M(e) || e !== this._$AH && e !== I) && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) (s = z(this, r[n + o], t, o)) === I && (s = this._$AH[o]), a ||= !M(s) || s !== this._$AH[o], s === L ? e = L : e !== L && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === L ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, at = class extends it {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === L ? void 0 : e;
	}
}, ot = class extends it {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== L);
	}
}, st = class extends it {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = z(this, e, t, 0) ?? L) === I) return;
		let n = this._$AH, r = e === L && n !== L || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== L && (n === L || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, ct = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		z(this, e);
	}
};
(0, w.litHtmlPolyfillSupport)?.(tt, rt), (w.litHtmlVersions ??= []).push("3.3.3");
var lt = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new rt(t.insertBefore(j(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, ut = globalThis, B = class extends C {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = lt(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return I;
	}
};
B._$litElement$ = !0, B.finalized = !0, ut.litElementHydrateSupport?.({ LitElement: B }), (0, ut.litElementPolyfillSupport)?.({ LitElement: B }), (ut.litElementVersions ??= []).push("4.2.2");
// ../../repo-template/frontend-template/node_modules/@lit/reactive-element/decorators/custom-element.js
var dt = (e) => (t, n) => {
	n === void 0 ? customElements.define(e, t) : n.addInitializer(() => {
		customElements.define(e, t);
	});
}, en = {
	attribute: !0,
	type: String,
	converter: b,
	reflect: !1,
	hasChanged: x
}, tn = (e = en, t, n) => {
	let { kind: r, metadata: i } = n, a = globalThis.litPropertyMetadata.get(i);
	if (a === void 0 && globalThis.litPropertyMetadata.set(i, a = /* @__PURE__ */ new Map()), r === "setter" && ((e = Object.create(e)).wrapped = !0), a.set(n.name, e), r === "accessor") {
		let { name: r } = n;
		return {
			set(n) {
				let i = t.get.call(this);
				t.set.call(this, n), this.requestUpdate(r, i, e, !0, n);
			},
			init(t) {
				return t !== void 0 && this.C(r, void 0, e, t), t;
			}
		};
	}
	if (r === "setter") {
		let { name: r } = n;
		return function(n) {
			let i = this[r];
			t.call(this, n), this.requestUpdate(r, i, e, !0, n);
		};
	}
	throw Error("Unsupported decorator location: " + r);
};
function V(e) {
	return (t, n) => typeof n == "object" ? tn(e, t, n) : ((e, t, n) => {
		let r = t.hasOwnProperty(n);
		return t.constructor.createProperty(n, e), r ? Object.getOwnPropertyDescriptor(t, n) : void 0;
	})(e, t, n);
}
// ../../repo-template/frontend-template/node_modules/@lit/reactive-element/decorators/state.js
function H(e) {
	return V({
		...e,
		state: !0,
		attribute: !1
	});
}
// dashboard/src/ambient-chrome.ts
var nn = "smarthome-tv-kiosk-css", rn = "\n  app-header,\n  ha-top-app-bar-fixed,\n  .header,\n  sl-tab-group,\n  hui-sections-view::part(header),\n  notification-manager,\n  ha-toast,\n  mwc-snackbar,\n  ha-connection-status,\n  ha-notification-manager {\n    display: none !important;\n    height: 0 !important;\n    min-height: 0 !important;\n    max-height: 0 !important;\n    opacity: 0 !important;\n    visibility: hidden !important;\n    pointer-events: none !important;\n  }\n  body,\n  home-assistant {\n    background: oklch(0.11 0.02 260) !important;\n  }\n", an = "\n  :host {\n    --header-height: 0px !important;\n    --mdc-top-app-bar-height: 0px !important;\n  }\n  app-header,\n  ha-top-app-bar-fixed,\n  .header,\n  sl-tab-group,\n  hui-sections-view::part(header),\n  notification-manager,\n  ha-toast,\n  mwc-snackbar,\n  ha-connection-status,\n  ha-notification-manager {\n    display: none !important;\n    height: 0 !important;\n    min-height: 0 !important;\n    max-height: 0 !important;\n    opacity: 0 !important;\n    visibility: hidden !important;\n    pointer-events: none !important;\n  }\n  #view,\n  .view-container {\n    min-height: 100vh !important;\n    height: 100vh !important;\n    padding-top: 0 !important;\n    margin-top: 0 !important;\n  }\n  home-assistant,\n  home-assistant-main,\n  ha-panel-lovelace,\n  hui-root {\n    background: oklch(0.11 0.02 260) !important;\n  }\n", on = [
	"home-assistant",
	"home-assistant-main",
	"ha-panel-lovelace",
	"hui-root",
	"notification-manager",
	"ha-notification-manager"
], U = /* @__PURE__ */ new Map(), sn = 0;
function W(e = typeof window < "u" ? window.location?.search ?? "" : "") {
	if (!e) return !1;
	try {
		let t = new URLSearchParams(e);
		return t.has("edit") ? t.get("edit") !== "0" : !1;
	} catch {
		return e.includes("edit=1");
	}
}
function cn(e) {
	return e.nodeType === 9;
}
function ln(e) {
	return !!(e && e.nodeType === 11 && "host" in e);
}
function un(e) {
	let t = e, n = 0;
	for (; t && n < 16;) {
		if (t.nodeType === 1) {
			let e = t.tagName.toLowerCase();
			if (e === "hui-panel-view") return !0;
			if (e === "hui-sections-view" || e === "hui-masonry-view") return !1;
		}
		let e = t.getRootNode?.();
		t = ln(e) ? e.host : t.parentNode, n += 1;
	}
	return !1;
}
function dn(e, t) {
	try {
		let n = e.querySelector(`#${nn}`);
		if (n && n.tagName.toLowerCase() === "style") {
			U.set(e, n);
			return;
		}
		let r = cn(e), i = (r ? e : e.ownerDocument ?? document).createElement("style");
		i.id = nn, i.textContent = t;
		let a = r ? e.head ?? e.documentElement : e;
		if (!a) return;
		a.appendChild(i), U.set(e, i);
	} catch {}
}
function er(e, t, n) {
	if (!(n > 8 || t.has(e))) {
		t.add(e), cn(e) ? dn(e, rn) : dn(e, an);
		for (let r of on) {
			let i;
			try {
				i = e.querySelectorAll(r);
			} catch {
				continue;
			}
			for (let e of Array.from(i)) e.shadowRoot && er(e.shadowRoot, t, n + 1);
		}
		for (let r of [
			"partial-panel-resolver",
			"ha-drawer",
			"hui-view"
		]) {
			let i;
			try {
				i = e.querySelectorAll(r);
			} catch {
				continue;
			}
			for (let e of Array.from(i)) e.shadowRoot && er(e.shadowRoot, t, n + 1);
		}
	}
}
function tr(e = document) {
	return W(e.defaultView?.location?.search ?? "") ? (rr(), !1) : (er(e, /* @__PURE__ */ new Set(), 0), !0);
}
function nr(e = document) {
	if (W(e.defaultView?.location?.search ?? "")) return () => {};
	sn += 1, tr(e);
	let t = 0, n = window.setInterval(() => {
		t += 1, W(e.defaultView?.location?.search ?? "") ? (rr(), window.clearInterval(n)) : (tr(e), t >= 12 && window.clearInterval(n));
	}, 500), r;
	typeof MutationObserver < "u" && e.body && ((r = new MutationObserver(() => {
		W(e.defaultView?.location?.search ?? "") || tr(e);
	})).observe(e.body, {
		childList: !0,
		subtree: !0
	}), window.setTimeout(() => r?.disconnect(), 1e4));
	let i = !1;
	return () => {
		i || (i = !0, window.clearInterval(n), r?.disconnect(), (sn = Math.max(0, sn - 1)) === 0 && rr());
	};
}
function rr() {
	for (let [, e] of U) try {
		e.remove();
	} catch {}
	U.clear();
	try {
		document.getElementById(nn)?.remove();
	} catch {}
}
// dashboard/src/ambient-live.ts
function ir(e) {
	if (!e) return !1;
	if (e.media_type === "video") return !0;
	let t = e.url.toLowerCase().split("?")[0];
	return t.endsWith(".mp4") || t.endsWith(".webm");
}
function ar(e, t, n, r, i) {
	return !e || !t || n || i || !ir(e) ? !1 : !r.has(e.url);
}
function or(e) {
	let t = e.filter((e) => !ir(e));
	return t.length ? t : e;
}
function sr(e, t, n) {
	if (n) return .72;
	let r = Math.min(.95, Math.max(.08, e));
	if (t < 5) return r;
	let i = Math.max(r, .62), a = Math.min(1, (t - 5) / 10);
	return Number((r + (i - r) * a).toFixed(2));
}
function G(e, t) {
	return "";
}
// dashboard/src/qr-encoder.ts
var cr = {
	1: {
		size: 21,
		totalData: 16,
		ecPerBlock: 10,
		blocks: [16],
		align: []
	},
	2: {
		size: 25,
		totalData: 28,
		ecPerBlock: 16,
		blocks: [28],
		align: [6, 18]
	},
	3: {
		size: 29,
		totalData: 44,
		ecPerBlock: 26,
		blocks: [44],
		align: [6, 22]
	},
	4: {
		size: 33,
		totalData: 64,
		ecPerBlock: 18,
		blocks: [32, 32],
		align: [6, 26]
	},
	5: {
		size: 37,
		totalData: 86,
		ecPerBlock: 24,
		blocks: [43, 43],
		align: [6, 30]
	},
	6: {
		size: 41,
		totalData: 108,
		ecPerBlock: 16,
		blocks: [
			27,
			27,
			27,
			27
		],
		align: [6, 34]
	},
	7: {
		size: 45,
		totalData: 124,
		ecPerBlock: 18,
		blocks: [
			31,
			31,
			31,
			31
		],
		align: [
			6,
			22,
			38
		]
	},
	8: {
		size: 49,
		totalData: 154,
		ecPerBlock: 22,
		blocks: [
			38,
			38,
			39,
			39
		],
		align: [
			6,
			24,
			42
		]
	},
	9: {
		size: 53,
		totalData: 182,
		ecPerBlock: 22,
		blocks: [
			36,
			36,
			36,
			37,
			37
		],
		align: [
			6,
			26,
			46
		]
	},
	10: {
		size: 57,
		totalData: 216,
		ecPerBlock: 26,
		blocks: [
			43,
			43,
			43,
			43,
			44
		],
		align: [
			6,
			28,
			50
		]
	}
}, lr = [
	21522,
	20773,
	24188,
	23371,
	17913,
	16590,
	20375,
	19104
], ur = {
	7: 31892,
	8: 34236,
	9: 39577,
	10: 42195
}, K = /* @__PURE__ */ new Uint8Array(512), dr = /* @__PURE__ */ new Uint8Array(256);
{
	let e = 1;
	for (let t = 0; t < 255; t++) K[t] = e, dr[e] = t, (e <<= 1) & 256 && (e ^= 285);
	for (let e = 255; e < 512; e++) K[e] = K[e - 255];
}
function ei(e, t) {
	return e === 0 || t === 0 ? 0 : K[dr[e] + dr[t]];
}
function ti(e) {
	let t = new Uint8Array([1]);
	for (let n = 0; n < e; n++) {
		let e = new Uint8Array(t.length + 1), r = K[n];
		for (let n = 0; n < t.length; n++) e[n] ^= t[n], e[n + 1] ^= ei(t[n], r);
		t = e;
	}
	return t;
}
function ni(e, t) {
	let n = ti(t), r = new Uint8Array(t);
	for (let i of e) {
		let e = i ^ r[0];
		r.copyWithin(0, 1), r[t - 1] = 0;
		for (let i = 0; i < t; i++) r[i] ^= ei(n[i + 1], e);
	}
	return r;
}
function ri(e) {
	for (let t = 1; t <= 10; t++) {
		let n = t >= 10 ? 20 : 12;
		if (e <= Math.floor((cr[t].totalData * 8 - n) / 8)) return t;
	}
	return 0;
}
function ii(e, t) {
	let n = cr[t], r = [], i = (e, t) => {
		for (let n = t - 1; n >= 0; n--) r.push(e >>> n & 1);
	};
	i(4, 4), i(e.length, t >= 10 ? 16 : 8);
	for (let t of e) i(t, 8);
	let a = n.totalData * 8;
	for (let e = 0; e < 4 && r.length < a; e++) r.push(0);
	for (; r.length % 8 != 0;) r.push(0);
	let o = new Uint8Array(n.totalData), s = r.length / 8;
	for (let e = 0; e < s; e++) {
		let t = 0;
		for (let n = 0; n < 8; n++) t = t << 1 | r[e * 8 + n];
		o[e] = t;
	}
	let c = [236, 17];
	for (let e = s, t = 0; e < n.totalData; e++, t = t + 1 & 1) o[e] = c[t];
	let l = [], u = [], d = 0;
	for (let e of n.blocks) {
		let t = o.subarray(d, d + e);
		l.push(t), u.push(ni(t, n.ecPerBlock)), d += e;
	}
	let f = [], p = Math.max(...n.blocks);
	for (let e = 0; e < p; e++) for (let t of l) e < t.length && f.push(t[e]);
	for (let e = 0; e < n.ecPerBlock; e++) for (let t of u) f.push(t[e]);
	return new Uint8Array(f);
}
function ai(e) {
	let { size: t, align: n } = cr[e], r = Array.from({ length: t }, () => new Int8Array(t)), i = Array.from({ length: t }, () => Array(t).fill(!1)), a = (e, n, a) => {
		e < 0 || n < 0 || e >= t || n >= t || (r[e][n] = +!!a, i[e][n] = !0);
	}, o = (e, n) => {
		for (let r = -1; r <= 7; r++) for (let i = -1; i <= 7; i++) {
			let o = e + r, s = n + i;
			o < 0 || s < 0 || o >= t || s >= t || a(o, s, r >= 0 && r <= 6 && i >= 0 && i <= 6 && (r === 0 || r === 6 || i === 0 || i === 6 || r >= 2 && r <= 4 && i >= 2 && i <= 4));
		}
	};
	o(0, 0), o(0, t - 7), o(t - 7, 0);
	for (let e = 8; e < t - 8; e++) a(6, e, e % 2 == 0), a(e, 6, e % 2 == 0);
	for (let e of n) for (let r of n) if (!(e <= 8 && r <= 8 || e <= 8 && r >= t - 9 || e >= t - 9 && r <= 8)) for (let t = -2; t <= 2; t++) for (let n = -2; n <= 2; n++) {
		let i = Math.max(Math.abs(t), Math.abs(n)) !== 1;
		a(e + t, r + n, i);
	}
	a(t - 8, 8, !0);
	for (let e = 0; e <= 8; e++) e !== 6 && (i[8][e] = !0, i[e][8] = !0);
	for (let e = 0; e < 8; e++) i[8][t - 1 - e] = !0;
	for (let e = 0; e < 7; e++) i[t - 1 - e][8] = !0;
	if (e >= 7) {
		let n = ur[e];
		for (let e = 0; e < 18; e++) {
			let r = (n >>> e & 1) == 1, i = Math.floor(e / 3), o = e % 3;
			a(i, t - 11 + o, r), a(t - 11 + o, i, r);
		}
	}
	return {
		grid: r,
		reserved: i
	};
}
function oi(e, t) {
	let n = e.length, r = lr[t];
	for (let t = 0; t <= 5; t++) e[8][t] = r >>> t & 1;
	e[8][7] = r >>> 6 & 1, e[8][8] = r >>> 7 & 1, e[7][8] = r >>> 8 & 1;
	for (let t = 9; t < 15; t++) e[14 - t][8] = r >>> t & 1;
	for (let t = 0; t < 7; t++) e[n - 1 - t][8] = r >>> t & 1;
	for (let t = 7; t < 15; t++) e[8][n - 15 + t] = r >>> t & 1;
}
function si(e, t, n) {
	let r = e.length, i = 0, a = n.length * 8, o = !0;
	for (let s = r - 1; s >= 1; s -= 2) {
		s === 6 && (s = 5);
		for (let c = 0; c < r; c++) {
			let l = o ? r - 1 - c : c;
			for (let r = 0; r < 2; r++) {
				let o = s - r;
				if (t[l][o]) continue;
				let c = !1;
				i < a && (c = (n[i >>> 3] >>> 7 - (i & 7) & 1) == 1, i++), e[l][o] = +!!c;
			}
		}
		o = !o;
	}
}
function ci(e, t, n) {
	switch (e) {
		case 0: return (t + n) % 2 == 0;
		case 1: return t % 2 == 0;
		case 2: return n % 3 == 0;
		case 3: return (t + n) % 3 == 0;
		case 4: return (Math.floor(t / 2) + Math.floor(n / 3)) % 2 == 0;
		case 5: return t * n % 2 + t * n % 3 == 0;
		case 6: return (t * n % 2 + t * n % 3) % 2 == 0;
		default: return ((t + n) % 2 + t * n % 3) % 2 == 0;
	}
}
function li(e) {
	let t = e.length, n = 0;
	for (let r = 0; r < t; r++) {
		let i = 1;
		for (let a = 1; a < t; a++) e[r][a] === e[r][a - 1] ? i++ : (i >= 5 && (n += 3 + (i - 5)), i = 1);
		i >= 5 && (n += 3 + (i - 5));
	}
	for (let r = 0; r < t; r++) {
		let i = 1;
		for (let a = 1; a < t; a++) e[a][r] === e[a - 1][r] ? i++ : (i >= 5 && (n += 3 + (i - 5)), i = 1);
		i >= 5 && (n += 3 + (i - 5));
	}
	return n;
}
function ui(e) {
	let t = new TextEncoder().encode(e), n = ri(t.length);
	if (n === 0) return "";
	let r = ii(t, n), { grid: i, reserved: a } = ai(n);
	si(i, a, r);
	let o = i.length, s = 1e400, c = i;
	for (let e = 0; e < 8; e++) {
		let t = i.map((e) => Int8Array.from(e));
		for (let n = 0; n < o; n++) for (let r = 0; r < o; r++) !a[n][r] && ci(e, n, r) && (t[n][r] ^= 1);
		oi(t, e);
		let n = li(t);
		n < s && (s = n, c = t);
	}
	let l = o + 4, u = [];
	for (let e = 0; e < o; e++) for (let t = 0; t < o; t++) c[e][t] && u.push(`M${t + 2},${e + 2}h1v1h-1z`);
	let d = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${l} ${l}" shape-rendering="crispEdges"><rect width="${l}" height="${l}" fill="#fff"/><path d="${u.join("")}" fill="#000"/></svg>`;
	return `data:image/svg+xml;utf8,${encodeURIComponent(d)}`;
}
// dashboard/src/ambient-scenarios.ts
var q = [
	"ambient",
	"media",
	"morning",
	"night-clock",
	"energy",
	"news"
], di = {
	ambient: "AMBIENT",
	media: "MEDIA PLAYBACK",
	morning: "MORNING",
	"night-clock": "NIGHT CLOCK",
	energy: "ENERGY",
	news: "NEWS & BRIEFING"
}, ea = {
	ambient: "AMBIENT",
	media: "MEDIA PLAYBACK",
	morning: "MORGEN & PENDELN",
	"night-clock": "NACHTUHR",
	energy: "ENERGIE & HAUS",
	news: "NEWS & BRIEFING"
}, ta = 3e5;
function na(e) {
	let t = Math.max(0, Math.floor(e || 0)), n = Math.floor(t / 3600), r = Math.floor(t % 3600 / 60), i = t % 60, a = (e) => String(e).padStart(2, "0");
	return n > 0 ? `${n}:${a(r)}:${a(i)}` : `${a(r)}:${a(i)}`;
}
var J = /* @__PURE__ */ new Map();
function ra(e) {
	if (!e || !/^https?:\/\//i.test(e)) return "";
	let t = J.get(e);
	if (t) return t;
	try {
		let t = ui(e);
		return t ? (J.size > 40 && J.clear(), J.set(e, t), t) : "";
	} catch {
		return "";
	}
}
function ia(e, t) {
	let n = e.attributes ?? {}, r = typeof n.paused_at == "string" && n.paused_at || typeof n.media_position_updated_at == "string" && n.media_position_updated_at || e.last_changed || e.last_updated;
	if (!r) return !0;
	let i = Date.parse(r);
	return Number.isNaN(i) ? !0 : t - i <= ta;
}
function aa(e, t) {
	let n = t.attributes ?? {}, r = String(n.media_title ?? n.friendly_name ?? e), i = typeof n.media_artist == "string" ? n.media_artist.trim() : "", a = [
		typeof n.media_series_title == "string" ? n.media_series_title.trim() : typeof n.series_title == "string" ? n.series_title.trim() : "",
		i,
		n.media_album_name
	].filter((e) => typeof e == "string" && e.trim().length > 0), o = Math.max(0, Math.floor(Number(n.media_duration ?? 0) || 0)), s = Math.max(0, Math.floor(Number(n.media_position ?? 0) || 0)), c = o > 0 ? Math.min(100, Math.max(0, s / o * 100)) : 0, l = typeof n.entity_picture == "string" && n.entity_picture.trim() ? n.entity_picture.trim() : typeof n.entity_picture_local == "string" && n.entity_picture_local.trim() ? n.entity_picture_local.trim() : void 0, u = typeof n.entity_picture_local == "string" && n.entity_picture_local.trim() ? n.entity_picture_local.trim() : l;
	return {
		entity_id: e,
		title: r,
		artist: i,
		subtitle: a.join(" • ") || String(n.app_name ?? n.friendly_name ?? ""),
		source: String(n.app_name ?? n.source ?? n.friendly_name ?? e.replace("media_player.", "")),
		state: t.state,
		picture: l,
		backdrop: u,
		progressPct: c,
		positionSec: s,
		durationSec: o
	};
}
function oa(e, t, n = [], r = Date.now()) {
	let i = /* @__PURE__ */ new Set(), a = [];
	for (let e of [...n, ...t]) {
		let t = typeof e == "string" ? e.trim() : "";
		t && !i.has(t) && (i.add(t), a.push(t));
	}
	if (!e?.states || !a.length) return null;
	let o = null;
	for (let t of a) {
		let n = e.states[t];
		if (n) {
			if (n.state === "playing") return aa(t, n);
			n.state === "paused" && !o && ia(n, r) && (o = {
				id: t,
				st: n
			});
		}
	}
	return o ? aa(o.id, o.st) : null;
}
function sa(e, t = []) {
	if (!e?.states) return [];
	let n = new Set(t.map((e) => e.toLowerCase()));
	return Object.entries(e.states).filter(([t, r]) => !(!t.startsWith("light.") || r.state !== "on" || n.has(t.toLowerCase()) || function(e, t) {
		let n = e?.entities?.[t];
		return !!(n?.hidden || n?.hidden_by);
	}(e, t) || t.endsWith("_all") || t.includes("_segment_"))).map(([e, t]) => typeof t.attributes?.friendly_name == "string" ? t.attributes.friendly_name : e.replace("light.", ""));
}
var ca = [
	"restmüll",
	"restmuell",
	"gelber sack",
	"gelbe tonne",
	"papier",
	"papiertonne",
	"biomüll",
	"biomuell",
	"biotonne",
	"müll",
	"muell",
	"abfuhr",
	"sperrmüll",
	"tonne",
	"trash",
	"waste",
	"recycling"
];
function la(e) {
	let t = e.trim().toLowerCase();
	return ca.some((e) => t.includes(e));
}
function ua(e, t) {
	let n = new Date(e);
	return n.getFullYear() === t.getFullYear() && n.getMonth() === t.getMonth() && n.getDate() === t.getDate();
}
function da(e, t = !1, n = !1) {
	let r = e.trim();
	if (!r) return {
		label: "",
		isAllDay: t,
		sortMs: 2 ** 53 - 1
	};
	let i = /^(\d{4})-(\d{2})-(\d{2})$/.exec(r), a = /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?/.exec(r);
	if (i) {
		let [, e, t, r] = i, a = new Date(Number(e), Number(t) - 1, Number(r)).getTime();
		return {
			label: n ? `${r}.${t}.${e}` : `${e}-${t}-${r}`,
			isAllDay: !0,
			sortMs: a
		};
	}
	if (a) {
		let [, e, r, i, o, s] = a, c = t || o === "00" && s === "00", l = new Date(Number(e), Number(r) - 1, Number(i), Number(o), Number(s)).getTime(), u = n ? `${i}.${r}.${e}` : `${e}-${r}-${i}`, d = n ? `${o}:${s} Uhr` : `${o}:${s}`;
		return {
			label: c ? u : `${u} · ${d}`,
			isAllDay: c,
			sortMs: l
		};
	}
	return {
		label: r,
		isAllDay: t,
		sortMs: 2 ** 53 - 1
	};
}
function eo(e, t, n = /* @__PURE__ */ new Date(), r = !1) {
	if (!e?.states || !t.length) return [];
	let i = new Date(n);
	i.setDate(n.getDate() + 1);
	let a = n.getHours(), o = [];
	for (let s of t) {
		let t = e.states[s], c = t?.attributes?.message;
		if (!t || t.state === "unknown" || t.state === "unavailable" || typeof c != "string" || !c.trim()) continue;
		let l = c.trim(), { label: u, isAllDay: d, sortMs: f } = da(typeof t.attributes?.start_time == "string" ? t.attributes.start_time : "", !!t.attributes?.all_day, r), p = la(l);
		if (p && f !== 2 ** 53 - 1 && ua(f, n) && a >= 9) continue;
		let m = [typeof t.attributes?.description == "string" ? t.attributes.description.trim() : "", typeof t.attributes?.location == "string" ? t.attributes.location.trim() : ""].filter(Boolean).join(" · "), h = d ? r ? "KALENDER • GANZTÄGIG" : "CALENDAR • ALL DAY" : r ? "KALENDER" : "CALENDAR", g = [u || s.replace("calendar.", ""), m].filter(Boolean).join(" · "), _ = "oklch(0.76 0.14 295)";
		p && f !== 2 ** 53 - 1 && ua(f, n) && a < 9 ? (h = r ? "HEUTE FRÜH • ABFUHR" : "TODAY MORNING • PICKUP", g = r ? `Abholung heute Morgen · ${u}` : `Pickup this morning · ${u}`, _ = "oklch(0.72 0.18 45)") : p && f !== 2 ** 53 - 1 && ua(f, i) && a >= 17 && (h = r ? "MORGEN FRÜH • ABFUHR" : "TOMORROW • PICKUP", g = r ? `Tonne rausstellen · ${u}` : `Put bin out · ${u}`, _ = "oklch(0.76 0.16 55)"), o.push({
			category: h,
			icon: "📅",
			title: l,
			subtitle: g,
			accent_hex: _,
			isAllDay: d,
			sortMs: f
		});
	}
	return o.sort((e, t) => e.isAllDay === t.isAllDay ? e.sortMs - t.sortMs : e.isAllDay ? 1 : -1), o;
}
function to(e) {
	return e.manual && e.manual !== "auto" && q.includes(e.manual) ? {
		scenario: e.manual,
		isAuto: !1
	} : e.hasWarning ? {
		scenario: "ambient",
		isAuto: !0
	} : e.hasMedia ? {
		scenario: "media",
		isAuto: !0
	} : e.hour >= 23 || e.hour < 6 ? {
		scenario: "night-clock",
		isAuto: !0
	} : (e.appliancesCount ?? 0) > 0 || (e.powerWatts ?? 0) >= 1800 ? {
		scenario: "energy",
		isAuto: !0
	} : e.hour >= 6 && e.hour < 10 ? {
		scenario: "morning",
		isAuto: !0
	} : {
		scenario: "ambient",
		isAuto: !0
	};
}
// dashboard/src/ambient-snapshot.ts
var no = "faserf-ha-offline-change", ro = "HA restarting / unreachable (last state)", Y = [
	{
		url: "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1920&q=85",
		title: "Yosemite Valley Mist",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1920&q=85",
		title: "Alpine Peaks",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1511497584788-87676104235f?auto=format&fit=crop&w=1920&q=85",
		title: "Forest Morning Fog",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1470071459604-3b5ec3a7fe05?auto=format&fit=crop&w=1920&q=85",
		title: "Highland Valley Glow",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1920&q=85",
		title: "Tropical Sunset Horizon",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=85",
		title: "Orbital Earth Night",
		source: "NASA / Curated",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1519681393784-d120267933ba?auto=format&fit=crop&w=1920&q=85",
		title: "Starry Snow Peaks",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1477959858617-67f85cf4f1df?auto=format&fit=crop&w=1920&q=85",
		title: "Metropolitan Twilight",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1501785888041-af3ef285b470?auto=format&fit=crop&w=1920&q=85",
		title: "Mountain Lake Reflection",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1441974231531-c6227db76b6e?auto=format&fit=crop&w=1920&q=85",
		title: "Sunlit Deep Forest",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1515694346937-94d85e41e6f0?auto=format&fit=crop&w=1920&q=85",
		title: "Rain Drops on Glass",
		source: "Curated 4K",
		media_type: "image"
	},
	{
		url: "https://images.unsplash.com/photo-1534088568595-a066f410bcda?auto=format&fit=crop&w=1920&q=85",
		title: "Dramatic Storm Clouds",
		source: "Curated 4K",
		media_type: "image"
	}
], io = {
	sunny: [
		"☀️",
		"Sonnig",
		"Sunny"
	],
	"clear-night": [
		"🌙",
		"Sternenklar",
		"Clear night"
	],
	clear: [
		"☀️",
		"Klar",
		"Clear"
	],
	partlycloudy: [
		"⛅",
		"Teilw. bewölkt",
		"Partly cloudy"
	],
	cloudy: [
		"☁️",
		"Bewölkt",
		"Cloudy"
	],
	fog: [
		"🌫️",
		"Nebel",
		"Fog"
	],
	rainy: [
		"🌧️",
		"Regen",
		"Rain"
	],
	pouring: [
		"🌧️",
		"Starkregen",
		"Heavy rain"
	],
	snowy: [
		"🌨️",
		"Schnee",
		"Snow"
	],
	"snowy-rainy": [
		"🌨️",
		"Schneeregen",
		"Sleet"
	],
	hail: [
		"🌨️",
		"Hagel",
		"Hail"
	],
	lightning: [
		"⛈️",
		"Gewitter",
		"Thunderstorm"
	],
	"lightning-rainy": [
		"⛈️",
		"Gewitter",
		"Thunderstorm"
	],
	windy: [
		"💨",
		"Windig",
		"Windy"
	],
	"windy-variant": [
		"💨",
		"Windig",
		"Windy"
	]
};
function ao(e) {
	let t = (e ?? "").trim().toLowerCase();
	return !t || t.startsWith("de");
}
function X(e, t) {
	if (!t || !e?.states) return;
	let n = e.states[t];
	return n && n.state !== "unknown" && n.state !== "unavailable" ? n.state : void 0;
}
function oo(e, t) {
	let n = X(e, t)?.toLowerCase();
	return n === "on" || n === "true" || n === "yes";
}
function so(e, t) {
	return e?.connected === !1 || t?.__faserfHaOffline === !0;
}
function co(e = "") {
	if (!e) return !1;
	try {
		return new URLSearchParams(e).has("kiosk");
	} catch {
		return e.includes("kiosk");
	}
}
function lo(e, t, n) {
	if (n && n !== "auto") return n;
	let r = X(t, e.mode_helper_entity);
	if (r && r !== "auto") return r;
	if (e.mode && e.mode !== "auto") return e.mode;
}
function uo(e, t, n) {
	if (!t || !e?.states) return { hasWarning: !1 };
	let r = e.states[t];
	if (!r || r.state === "unknown" || r.state === "unavailable") return { hasWarning: !1 };
	let i = typeof r.attributes?.warning_1_name == "string" ? r.attributes.warning_1_name.trim() : "";
	if (i) return {
		warning: i,
		hasWarning: !0
	};
	let a = typeof r.attributes?.warning_1_headline == "string" ? r.attributes.warning_1_headline.trim() : "";
	if (a) return {
		warning: a,
		hasWarning: !0
	};
	let o = r.state.trim(), s = o.toLowerCase();
	if (!o || s === "0" || s === "none" || s === "off" || s === "level 0") return { hasWarning: !1 };
	if (/^\d+$/.test(o)) {
		let e = Number(o);
		return e <= 0 ? { hasWarning: !1 } : {
			warning: n ? `Wetterwarnung (Stufe ${e})` : `Weather warning (Level ${e})`,
			hasWarning: !0
		};
	}
	return {
		warning: o,
		hasWarning: !0
	};
}
function es(e) {
	return e?.length ? e.map((e) => typeof e == "string" ? {
		url: e,
		title: "",
		source: ""
	} : e).filter((e) => !!e.url) : [];
}
function ts(e, t, n, r) {
	let i = /* @__PURE__ */ new Set(), a = [], o = (e) => {
		let t = e?.url?.trim();
		t && !i.has(t) && (i.add(t), a.push({
			...e,
			url: t
		}));
	};
	for (let t of es(e)) o(t);
	t && o({
		url: t,
		title: "",
		source: "Custom"
	});
	for (let e of n ?? []) o(e);
	for (let e of r ?? []) o(e);
	if (a.length < 2) for (let e of Y) o(e);
	return a.length > 0 ? a : Y;
}
function ns(e, t, n, r, i = []) {
	let a = ao(e.locale ?? t?.language), o = oa(t, e.media_entities ?? [], i, n.getTime()), { warning: s, hasWarning: c } = uo(t, e.warning_entity, a), l = e.power_entity ?? e.energy_entity, u = X(t, l), d = l ? String(t?.states[l]?.attributes?.unit_of_measurement ?? "W") : "W", f = u !== void 0 && !Number.isNaN(Number(u)) ? Math.round(Number(u)) : null, { scenario: p, isAuto: m } = to({
		manual: lo(e, t, r),
		hasMedia: o !== null,
		hasWarning: c,
		hour: n.getHours(),
		powerWatts: f ?? 0
	}), h = e.weather_entity ? t?.states[e.weather_entity] : void 0, g;
	if (h && h.state !== "unknown" && h.state !== "unavailable") {
		let [t, n] = function(e, t) {
			let n = e ? io[e] : void 0;
			return n ? [n[0], t ? n[1] : n[2]] : ["🌤️", e ?? ""];
		}(h.state, a), r = e.location_label ?? (typeof h.attributes?.friendly_name == "string" ? h.attributes.friendly_name : "");
		g = {
			temp: typeof h.attributes?.temperature == "number" || typeof h.attributes?.temperature == "string" ? h.attributes.temperature : void 0,
			state: h.state,
			condition: typeof h.attributes?.condition == "string" ? h.attributes.condition : void 0,
			icon: t,
			label: n,
			locationLabel: r
		};
	}
	let _ = e.rain_entity ?? e.precipitation_entity, v = X(t, _), y = _ ? String(t?.states[_]?.attributes?.unit_of_measurement ?? "%") : "%", b = e.commute_entity ?? e.transit_entities?.[0], x = X(t, b)?.trim(), S = b ? String(t?.states[b]?.attributes?.unit_of_measurement ?? "").trim() : "", C = oo(t, e.commute_delay_entity), w = oo(t, e.commute_cancel_entity), T = e.commute_label?.trim() || (a ? "Pendeln" : "Commute"), E;
	if (x !== void 0 || C || w) {
		let e = x ? /^-?\d+([.,]\d+)?$/.test(x) ? Number(x.replace(",", ".")) <= 0 ? a ? `${T} jetzt!` : `${T} now!` : `${T} in ${Math.round(Number(x.replace(",", ".")))} ${S || "min"}` : `${T} ${x}` : w ? a ? `${T}: Ausfall` : `${T}: Cancelled` : a ? `${T}: Verspätung` : `${T}: Delayed`;
		E = {
			value: x ?? (w ? "Cancelled" : "Delayed"),
			unit: S,
			formatted: `${e}${x && w ? a ? " · Ausfall" : " · Cancelled" : x && C ? a ? " · Versp." : " · Delayed" : ""}`,
			delayed: C,
			cancelled: w
		};
	}
	let D = eo(t, e.calendar_entities ?? [], n, a), O = D[0], k = sa(t, e.excluded_lights ?? []);
	return {
		weather: g,
		rain: v === void 0 ? void 0 : {
			value: v,
			unit: y
		},
		warning: s,
		hasWarning: c,
		commute: E,
		energy: u === void 0 ? void 0 : {
			value: u,
			unit: d,
			watts: f
		},
		media: o,
		calendar: O ? {
			title: O.title,
			startTime: O.subtitle
		} : void 0,
		calendarEvents: D,
		activeLights: k,
		lightsCount: k.length,
		scenario: p,
		isAuto: m,
		updatedAt: n.getTime()
	};
}
function rs(e, t, n, r) {
	let i = [];
	if (e.hasWarning && e.warning && i.push({
		category: n ? "WETTERWARNUNG" : "WEATHER WARNING",
		icon: "⚠️",
		title: e.warning,
		subtitle: n ? "Aktuelle Warnlage aktiv · QR für Details" : "Active weather warning · Scan QR for details",
		accent_hex: "oklch(0.66 0.21 25)",
		qr_url: "https://www.wettergefahren.de/"
	}), e.commute && (e.commute.delayed || e.commute.cancelled)) {
		let t = r?.trim() || (n ? "ÖPNV" : "Transit");
		i.push({
			category: e.commute.cancelled ? n ? `${t} AUSFALL` : `${t} CANCELLED` : n ? `${t} VERSPÄTUNG` : `${t} DELAYED`,
			icon: "🚆",
			title: e.commute.formatted,
			subtitle: n ? "Störung gemeldet · Alternativen prüfen" : "Disruption reported · Check alternate routes",
			accent_hex: "oklch(0.77 0.16 70)"
		});
	}
	for (let e of t?.insights ?? []) {
		let t = e.qr_url ?? (e.category?.toUpperCase().includes("NEWS") ? n ? "https://news.google.com/?hl=de&gl=DE&ceid=DE:de" : "https://news.google.com/" : void 0);
		i.push(t ? {
			...e,
			qr_url: t
		} : e);
	}
	let a = e.calendarEvents.filter((e) => !e.isAllDay), o = e.calendarEvents.filter((e) => e.isAllDay);
	return i.splice(Math.min(i.length, 1), 0, ...a), i.push(...o), i.length || i.push({
		category: "SMART HOME AMBIENT",
		icon: "✨",
		title: "Home Assistant Live",
		subtitle: n ? "Bereit für Wetter, Pendeln, Medien und Briefings." : "Ready for weather, commute, media, and briefings.",
		accent_hex: "oklch(0.75 0.14 235)"
	}), i;
}
function is(e, t, n) {
	let r = [];
	if (n.showSmarthome) {
		if (e.energy) {
			let t = e.energy.watts !== null && e.energy.unit === "W" ? `${e.energy.watts} W` : `${e.energy.value} ${e.energy.unit}`.trim();
			r.push(`⚡ ${t}`);
		}
		let t = n.isDe ? e.lightsCount === 1 ? "Licht" : "Lichter" : e.lightsCount === 1 ? "Light" : "Lights";
		r.push(`💡 ${e.lightsCount} ${t}`);
	}
	e.commute?.formatted && r.push(`🚆 ${e.commute.formatted}`), n.showMedia && e.media && r.push(`🎵 ${e.media.title.slice(0, 26)}`);
	let i = [], a = [
		"⚡",
		"💡",
		"🚆",
		"🎵"
	];
	for (let e of t?.kpis ?? []) !a.some((t) => e.startsWith(t)) && !i.includes(e) && i.push(e);
	return {
		pinned: r,
		secondary: i
	};
}
// dashboard/src/ambient-render.ts
function as(e, t = !1, n = !1) {
	let r = e.state === "paused", i = r ? t ? "Pausiert" : "Paused" : t ? "Wiedergabe" : "Playing", a = e.durationSec > 0 || e.progressPct > 0, o = G("media", n && !r);
	return F`
    <div class="media-hero ${r ? "is-paused" : "is-playing"}">
      ${e.picture ? F`<img class="media-art" src=${e.picture} alt=${e.title} />` : L}
      <div class="media-meta">
        <div class="media-badges">
          <span class="media-src"><span class=${o}>🎬</span> ${e.source}</span>
          <span class="media-status ${r ? "paused" : "playing"}">
            <span class="status-dot"></span>${i}
          </span>
        </div>
        <div class="media-title">${e.title}</div>
        ${e.subtitle ? F`<div class="media-sub">${e.subtitle}</div>` : L}
        ${a ? F`
              <div class="media-progress">
                <div class="progress-wrap">
                  <div class="progress-fill" style=${`width:${e.progressPct}%`}></div>
                </div>
                ${e.durationSec > 0 ? F`
                      <div class="progress-times">
                        <span>${na(e.positionSec)}</span>
                        <span>${na(e.durationSec)}</span>
                      </div>
                    ` : L}
              </div>
            ` : L}
      </div>
    </div>
  `;
}
function os(e, t, n = !1) {
	let r = e.energy ? e.energy.watts !== null && e.energy.unit === "W" ? `${e.energy.watts} W` : `${e.energy.value} ${e.energy.unit}`.trim() : "—", i = t ? e.lightsCount === 1 ? "aktive Lampe" : "aktive Lampen" : e.lightsCount === 1 ? "active light" : "active lights";
	return F`
    <div class="energy-grid">
      <div class="card" style="border-color:rgba(52,211,153,.45)">
        <div class="cat" style="color:var(--ambient-ok)"><span class=${G("energy", n)}>⚡</span> ${t ? "ENERGIE LIVE" : "ENERGY LIVE"}</div>
        <div class="power-big">${r}</div>
        <div class="csub">${e.lightsCount} ${i}</div>
      </div>
      <div class="card" style="border-color:rgba(251,191,36,.4)">
        <div class="cat" style="color:var(--ambient-warn)">
          <span class=${G("light", n)}>💡</span> ${t ? "AKTIVE LICHTER & GERÄTE" : "ACTIVE LIGHTS & DEVICES"}
        </div>
        <div class="list-pills">
          ${e.activeLights.length ? e.activeLights.slice(0, 10).map((e) => F`<span class="chip">${e}</span>`) : F`<span class="csub">
                ${t ? "Alle Lichter sind ausgeschaltet." : "All lights are turned off."}
              </span>`}
        </div>
      </div>
    </div>
  `;
}
function ss(e) {
	let { snap: t, showMedia: n, payload: r, cards: i } = e, a = r?.commute_status || t.commute?.formatted, o = t.alerts?.[0];
	return F`
    ${o ? F`
          <div class="mid">
            <div class="pill alert ${o.severity === "critical" ? "critical" : ""}">
              ⚠️ ${o.title}
            </div>
            ${a ? F`<div class="pill">🚆 ${a}</div>` : L}
            ${n && t.media ? F`<div class="pill media">🎵 ${t.media.title}</div>` : L}
          </div>
        ` : t.scenario === "morning" && a ? F`
            <div class="mid">
              <div class="pill">🚆 ${a}</div>
              ${n && t.media ? F`<div class="pill media">🎵 ${t.media.title}</div>` : L}
            </div>
          ` : n && t.media ? F`<div class="mid"><div class="pill media">🎵 ${t.media.title}</div></div>` : L}
    <div class="insights ${e.hasPinnedAlert && i.length > 1 ? "split" : ""}">
      ${i.map((t, n) => {
		let r = ra(t.qr_url), a = t.triage_tier === "urgent" || t.triage_tier === "critical" || t.kind === "camera_alert", o = typeof t.live_card?.progress == "number" ? Math.max(0, Math.min(100, t.live_card.progress)) : null;
		return F`
          <div class="card ${a ? "urgent" : ""}" style=${`border-color:${t.accent_hex || "rgba(255,255,255,0.16)"}`}>
            <div class="card-row">
              ${t.image_url ? F`<img class="snap-thumb" src=${t.image_url} alt=${t.title} />` : L}
              <div class="card-body">
                <div class="cat" style=${`color:${t.accent_hex || "var(--ambient-accent)"}`}>
                  ${t.icon || "✨"} ${t.category}${t.live_card?.eta_text ? ` · ${t.live_card.eta_text}` : ""}
                </div>
                <div class="ctitle">${t.title}</div>
                <div class="csub">${t.subtitle}</div>
                ${n === i.length - 1 && (e.rotationCount ?? 0) > 1 ? F`<div class="rot-dots">${Array.from({ length: Math.min(7, e.rotationCount) }, (t, n) => F`<span class="rot-dot ${n === (e.rotationIndex ?? 0) % Math.min(7, e.rotationCount) ? "active" : ""}"></span>`)}</div>` : L}
              </div>
              ${r ? F`<div class="qr-box">
                    <img class="qr-img" src=${r} alt="QR" />
                    <span class="qr-lbl">${t.qr_caption || "Scan"}</span>
                  </div>` : L}
            </div>
            ${o === null ? L : F`<div class="live-track"><div class="live-fill" style=${`width:${o}%;background:${t.accent_hex || "var(--ambient-accent)"}`}></div></div>`}
          </div>
        `;
	})}
    </div>
  `;
}
function cs(e) {
	let { snap: t, isDe: n, offline: r, hhmm: i, sec: a, showSeconds: o, dateStr: s, showWeather: c, hourly: l, payload: u } = e, d = t.isAuto ? "AUTO" : n ? "MANUELL" : "MANUAL", f = e.spatialMode ?? "subtle";
	return F`
    <div class="stage" data-spatial=${f} style=${f === "off" ? "" : `--spatial-intensity:${e.spatialIntensity ?? 1}`}>
      <div
        class="bg ${e.showingA ? "show" : ""} ${e.kb ? "kb" : ""} ${e.useMediaBg ? "dim-art" : ""}"
        style=${`background-image:url('${e.bgA}')`}
      ></div>
      <div
        class="bg ${e.showingA ? "" : "show"} ${e.kb ? "kb" : ""} ${e.useMediaBg ? "dim-art" : ""}"
        style=${`background-image:url('${e.bgB}')`}
      ></div>
      ${e.liveVideoUrl && !e.useMediaBg ? F`<video
            class="bg-video"
            src=${e.liveVideoUrl}
            poster=${e.livePosterUrl || e.bgA || ""}
            autoplay
            muted
            loop
            playsinline
            preload="auto"
            @error=${() => e.onVideoError?.()}
          ></video>` : L}
      <div class="vignette ${t.scenario === "night-clock" ? "night" : ""}"></div>
      <div class="dim" style=${`opacity:${e.dimOpacity}`}></div>

      <div class="content" style=${`transform:translate(${e.shift.x}px, ${e.shift.y}px)`}>
        <div class="top">
          <div>
            <div class="badge-row">
              <span class="mode-badge">
                ${d} • ${function(e, t) {
		return (t ? ea : di)[e];
	}(t.scenario, n)}
              </span>
              ${r ? F`<span class="offline-pill" role="status" aria-live="polite">
                    <span class="offline-dot"></span>${n ? "HA startet neu / nicht erreichbar (letzter Stand)" : ro}
                  </span>` : L}
            </div>
            ${t.scenario === "night-clock" ? L : F`
                  <div class="clock-wrap">
                    <span class="clock">${i}</span>
                    ${o ? F`<span class="sec">${a}</span>` : L}
                  </div>
                  <div class="date">${s}</div>
                `}
          </div>

          ${c && t.weather ? F`
                <div class="weather">
                  <div class="w-main">
                    <span class=${t.weather.condition ?? t.weather.state, e.liveVideoUrl, ""}>${t.weather.icon}</span>
                    ${t.weather.temp === void 0 ? u?.weather_formatted || t.weather.label || "—" : `${t.weather.temp}°C`}
                  </div>
                  <div class="w-sub">
                    ${[
		t.weather.label,
		t.weather.locationLabel,
		t.rain ? `💧 ${t.rain.value}${t.rain.unit}` : ""
	].filter(Boolean).join(" · ")}
                  </div>
                  <div class="chips">
                    ${l.map((e) => F`<span class="chip">${e.time} ${e.icon} ${e.temp}</span>`)}
                    ${t.hasWarning && t.warning ? F`<span class="chip warn"><span class=${G("warn", !!e.liveVideoUrl)}>⚠️</span> ${t.warning}</span>` : L}
                  </div>
                </div>
              ` : L}
        </div>

        ${t.scenario === "night-clock" ? F`
              <div class="night-center">
                <div class="clock hero">${i}</div>
                <div class="date">${s}</div>
              </div>
            ` : t.scenario === "media" && t.media ? as(t.media, n, !!e.liveVideoUrl) : t.scenario === "energy" ? os(t, n, !!e.liveVideoUrl) : ss(e)}

        <div class="bottom">
          <div class="kpi-groups">
            <div class="kpis">${e.pinned.map((e) => F`<span class="kpi pinned">${e}</span>`)}</div>
            ${e.secSlice.length && t.scenario !== "night-clock" ? F`<div class="kpis">${e.secSlice.map((e) => F`<span class="kpi">${e}</span>`)}</div>` : L}
          </div>
          <div class="credit">${e.creditText}</div>
        </div>
      </div>
    </div>
  `;
}
// dashboard/src/ambient-spatial.ts
var ls = "faserf-spatial-depth-change", us = .55;
function ds(e) {
	let t = typeof e == "string" ? e.trim().toLowerCase() : "";
	return t === "off" || t === "none" || t === "false" || t === "0" ? "off" : t === "cinema" || t === "cinematic" || t === "high" || t === "strong" ? "cinema" : "subtle";
}
function ec(e) {
	let t = ds(e.bridge?.mode ?? e.configuredMode);
	if (t === "off" || e.reducedMotion || e.scenario === "night-clock" || e.bridge?.nightFlat) return {
		mode: "off",
		intensity: 0
	};
	let n = Math.max(0, Math.min(1, 1 - Math.max(0, Math.min(1, e.dimOpacity)))), r = typeof e.bridge?.dimFactor == "number" && Number.isFinite(e.bridge.dimFactor) ? Math.max(0, Math.min(1, e.bridge.dimFactor)) : 1, i = Math.min(n, r);
	if (i <= .55) return {
		mode: "off",
		intensity: 0
	};
	let a = i >= .85 ? 1 : (i - us) / .29999999999999993;
	return {
		mode: t,
		intensity: Number(a.toFixed(3))
	};
}
// dashboard/src/ambient-spatial-styles.ts
var tc = o`
  .stage[data-spatial="subtle"] {
    --sp-amp: var(--spatial-intensity, 1);
    --sp-sway: calc(1.5deg * var(--sp-amp));
    --sp-cover: calc(2.5deg * var(--sp-amp));
    --sp-drift: calc(10px * var(--sp-amp));
    --sp-shadow-card: var(
      --faserf-shadow-spatial-card,
      0 2px 6px oklch(0 0 0 / 0.2),
      0 14px 34px oklch(0 0 0 / 0.34),
      inset 0 1px 0 oklch(1 0 0 / 0.16)
    );
    --sp-shadow-hero: var(
      --faserf-shadow-spatial-hero,
      0 4px 12px oklch(0 0 0 / 0.28),
      0 24px 60px oklch(0 0 0 / 0.46),
      inset 0 1px 0 oklch(1 0 0 / 0.2)
    );
    perspective: var(--faserf-spatial-perspective, 1200px);
  }
  .stage[data-spatial="cinema"] {
    --sp-amp: var(--spatial-intensity, 1);
    --sp-sway: calc(2.4deg * var(--sp-amp));
    --sp-cover: calc(4.5deg * var(--sp-amp));
    --sp-drift: calc(18px * var(--sp-amp));
    --sp-shadow-card: 0 3px 10px oklch(0 0 0 / 0.28), 0 20px 48px oklch(0 0 0 / 0.46), inset 0 1px 0 oklch(1 0 0 / 0.22);
    --sp-shadow-hero: 0 6px 18px oklch(0 0 0 / 0.36), 0 30px 72px oklch(0 0 0 / 0.56), inset 0 1px 0 oklch(1 0 0 / 0.26);
    perspective: var(--faserf-spatial-perspective, 1200px);
  }
  .stage[data-spatial="off"] {
    --sp-amp: 0;
    --sp-sway: 0deg;
    --sp-cover: 0deg;
    --sp-drift: 0px;
  }

  /* Layer 0: Subtle opposing backdrop drift paired harmoniously with Ken Burns */
  .stage[data-spatial="subtle"] .bg.kb,
  .stage[data-spatial="cinema"] .bg.kb {
    animation: sp-bg-kb-drift var(--faserf-spatial-drift-duration, 34s) ease-in-out infinite alternate;
  }
  @keyframes sp-bg-kb-drift {
    0% { transform: scale(1.03) translate3d(calc(var(--sp-drift) * -1), calc(var(--sp-drift) * -0.45), 0); }
    50% { transform: scale(1.06) translate3d(0, calc(var(--sp-drift) * 0.35), 0); }
    100% { transform: scale(1.08) translate3d(var(--sp-drift), calc(var(--sp-drift) * -0.25), 0); }
  }

  /* Layer 1: Atmospheric depth halo & floating typography dual shadows */
  .stage[data-spatial="subtle"] .vignette::after,
  .stage[data-spatial="cinema"] .vignette::after {
    content: "";
    position: absolute;
    inset: 0;
    background: radial-gradient(
      ellipse 78% 58% at 50% 18%,
      oklch(0.75 0.08 235 / calc(0.11 * var(--sp-amp))),
      transparent 70%
    );
    pointer-events: none;
  }
  .stage[data-spatial="subtle"] .clock,
  .stage[data-spatial="cinema"] .clock {
    text-shadow: 0 3px 10px oklch(0 0 0 / 0.42), 0 14px 36px oklch(0 0 0 / 0.62);
  }
  .stage[data-spatial="subtle"] .w-main,
  .stage[data-spatial="cinema"] .w-main {
    text-shadow: 0 2px 8px oklch(0 0 0 / 0.42), 0 10px 26px oklch(0 0 0 / 0.56);
  }

  /* Layer 2: Floating glass cards & KPI pills with dual shadow, top specular rim & gentle 24s sway */
  .stage[data-spatial="subtle"] .content,
  .stage[data-spatial="cinema"] .content {
    transform-style: preserve-3d;
  }
  .stage[data-spatial="subtle"] .card,
  .stage[data-spatial="cinema"] .card {
    position: relative;
    overflow: hidden;
    box-shadow: var(--sp-shadow-card);
    transform-style: preserve-3d;
    will-change: transform;
    animation: sp-card-sway var(--faserf-spatial-sway-duration, 24s) ease-in-out infinite;
  }
  .stage[data-spatial="subtle"] .card:nth-child(2n),
  .stage[data-spatial="cinema"] .card:nth-child(2n) {
    animation-delay: -8s;
  }
  .stage[data-spatial="subtle"] .card:nth-child(3n),
  .stage[data-spatial="cinema"] .card:nth-child(3n) {
    animation-delay: -16s;
  }
  .stage[data-spatial="subtle"] .card::before,
  .stage[data-spatial="cinema"] .card::before,
  .stage[data-spatial="subtle"] .media-hero::before,
  .stage[data-spatial="cinema"] .media-hero::before {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: inherit;
    background: linear-gradient(165deg, oklch(1 0 0 / 0.14) 0%, oklch(1 0 0 / 0.03) 26%, transparent 52%);
    pointer-events: none;
  }
  .stage[data-spatial="subtle"] .kpi,
  .stage[data-spatial="cinema"] .kpi,
  .stage[data-spatial="subtle"] .chip,
  .stage[data-spatial="cinema"] .chip,
  .stage[data-spatial="subtle"] .pill,
  .stage[data-spatial="cinema"] .pill {
    box-shadow: 0 2px 6px oklch(0 0 0 / 0.2), 0 10px 24px oklch(0 0 0 / 0.3), inset 0 1px 0 oklch(1 0 0 / 0.16);
  }

  /* Layer 3: Media-Hero spatial stage + angled 3D poster with tinted underglow */
  .stage[data-spatial="subtle"] .media-hero,
  .stage[data-spatial="cinema"] .media-hero {
    position: relative;
    box-shadow: var(--sp-shadow-hero);
    transform-style: preserve-3d;
    will-change: transform;
    animation: sp-hero-sway var(--faserf-spatial-sway-duration, 24s) ease-in-out infinite;
  }
  .stage[data-spatial="subtle"] .media-art,
  .stage[data-spatial="cinema"] .media-art {
    transform: rotateY(var(--sp-cover)) translateZ(16px);
    box-shadow:
      0 8px 20px oklch(0 0 0 / 0.45),
      0 22px 48px oklch(0 0 0 / 0.62),
      0 12px 32px oklch(0.68 0.16 285 / calc(0.28 * var(--sp-amp)));
    transition: transform 1.2s ease-in-out;
  }

  @keyframes sp-card-sway {
    0%, 100% {
      transform: perspective(var(--faserf-spatial-perspective, 1200px)) rotateX(calc(var(--sp-sway) * 0.45)) rotateY(calc(var(--sp-sway) * -0.75)) translate3d(0, 0, 10px);
    }
    50% {
      transform: perspective(var(--faserf-spatial-perspective, 1200px)) rotateX(calc(var(--sp-sway) * -0.45)) rotateY(calc(var(--sp-sway) * 0.75)) translate3d(0, -3px, 16px);
    }
  }
  @keyframes sp-hero-sway {
    0%, 100% {
      transform: perspective(var(--faserf-spatial-perspective, 1200px)) rotateX(calc(var(--sp-sway) * 0.5)) rotateY(calc(var(--sp-sway) * -0.85)) translate3d(0, 0, 18px);
    }
    50% {
      transform: perspective(var(--faserf-spatial-perspective, 1200px)) rotateX(calc(var(--sp-sway) * -0.4)) rotateY(calc(var(--sp-sway) * 0.85)) translate3d(0, -4px, 24px);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .stage[data-spatial] .bg.kb,
    .stage[data-spatial] .card,
    .stage[data-spatial] .media-hero,
    .stage[data-spatial] .media-art {
      animation: none !important;
      transform: none !important;
    }
  }
`, nc = o`
  :host {
    display: block;
    color: var(--ambient-fg, oklch(0.985 0.005 250));
    font-family: var(--faserf-font-sans, system-ui, -apple-system, "Segoe UI", sans-serif);
    overflow: hidden;
    background: var(--ambient-bg, oklch(0.11 0.02 260));
    --ambient-bg: oklch(0.11 0.02 260);
    --ambient-fg: oklch(0.985 0.005 250);
    --ambient-fg-muted: oklch(0.86 0.015 255);
    --ambient-surface: oklch(0.17 0.025 260 / 0.46);
    --ambient-border: oklch(1 0 0 / 0.14);
    --ambient-accent: var(--faserf-info, oklch(0.75 0.14 235));
    --ambient-ok: var(--faserf-ok, oklch(0.76 0.15 160));
    --ambient-warn: var(--faserf-warn, oklch(0.82 0.15 80));
    --ambient-media: oklch(0.76 0.14 295);
    --ambient-pure-white: oklch(1 0 0);
    --ambient-pure-black: oklch(0 0 0);
  }
  :host([panel]),
  :host(.kiosk) {
    position: fixed;
    inset: 0;
    z-index: 9;
    width: 100vw;
    height: 100vh;
  }
  .stage {
    position: relative;
    width: 100%;
    height: 100%;
    min-height: 360px;
    overflow: hidden;
    background: var(--ambient-bg);
  }
  :host([panel]) .stage,
  :host(.kiosk) .stage {
    min-height: 100vh;
  }
  .bg {
    position: absolute;
    inset: 0;
    background-size: cover;
    background-position: center;
    opacity: 0;
    transition: opacity 1.4s ease-in-out;
    will-change: transform, opacity;
  }
  .bg.show { opacity: 1; }
  .bg-video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; pointer-events: none; transition: opacity 1.2s ease-in-out; }
  .bg.kb { animation: kb 34s linear infinite alternate; }
  .live-icon { display: inline-block; }
  .bg.dim-art {
    filter: blur(8px) brightness(0.58) saturate(1.15);
    transform: scale(1.06);
  }
  @keyframes kb {
    from { transform: scale(1); }
    to { transform: scale(1.06); }
  }
  .vignette {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(2, 6, 23, 0.44) 0%, rgba(2, 6, 23, 0.14) 42%, rgba(2, 6, 23, 0.66) 100%);
    pointer-events: none;
  }
  .vignette.night {
    background: radial-gradient(circle at 50% 45%, rgba(2, 6, 23, 0.55) 0%, rgba(2, 6, 23, 0.92) 85%);
  }
  .dim {
    position: absolute;
    inset: 0;
    background: var(--ambient-pure-black);
    pointer-events: none;
    transition: opacity 1s ease;
  }
  .content {
    position: relative;
    z-index: 2;
    height: 100%;
    box-sizing: border-box;
    padding: 2.6rem 3.4rem 1.8rem;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 1rem;
    transition: transform 2s ease-in-out;
  }
  .top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 2rem;
  }
  .badge-row {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.55rem;
    margin-bottom: 0.55rem;
  }
  .mode-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.72rem;
    letter-spacing: 0.1em;
    font-weight: 700;
    text-transform: uppercase;
    color: rgba(226, 232, 240, 0.85);
    background: rgba(15, 23, 42, 0.42);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 999px;
    padding: 0.22rem 0.7rem;
    backdrop-filter: blur(10px);
  }
  .offline-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.22rem 0.75rem;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.74);
    border: 1px solid rgba(251, 191, 36, 0.45);
    color: var(--ambient-warn);
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.01em;
    backdrop-filter: blur(10px);
  }
  .offline-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--ambient-warn);
    box-shadow: 0 0 8px rgba(251, 191, 36, 0.8);
    animation: pulse-dot 2s ease-in-out infinite;
  }
  @keyframes pulse-dot {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.35; }
  }
  .clock-wrap {
    display: flex;
    align-items: baseline;
    gap: 0.25rem;
    line-height: 0.94;
    font-variant-numeric: tabular-nums;
  }
  .clock {
    font-size: clamp(4.2rem, 8.2vw, 7.2rem);
    font-weight: 700;
    letter-spacing: -0.04em;
    text-shadow: 0 4px 22px rgba(0, 0, 0, 0.55);
  }
  .clock.hero {
    font-size: clamp(6rem, 13vw, 11rem);
    font-weight: 300;
    letter-spacing: -0.05em;
  }
  .sec {
    font-size: clamp(1.8rem, 3vw, 2.8rem);
    font-weight: 500;
    color: rgba(203, 213, 225, 0.85);
  }
  .date {
    font-size: clamp(1.15rem, 1.9vw, 1.65rem);
    color: rgba(226, 232, 240, 0.92);
    margin-top: 0.4rem;
    font-weight: 500;
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.5);
  }
  .weather { text-align: right; max-width: 46%; }
  .w-main {
    font-size: clamp(2rem, 3.6vw, 3.1rem);
    font-weight: 700;
    text-shadow: 0 4px 18px rgba(0, 0, 0, 0.55);
  }
  .w-sub {
    font-size: clamp(0.96rem, 1.35vw, 1.2rem);
    color: rgba(226, 232, 240, 0.9);
    margin-top: 0.2rem;
    text-shadow: 0 2px 8px rgba(0, 0, 0, 0.5);
  }
  .chips {
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    gap: 0.45rem;
    margin-top: 0.55rem;
  }
  .chip {
    background: rgba(15, 23, 42, 0.42);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.14);
    padding: 0.3rem 0.72rem;
    border-radius: 10px;
    font-size: 0.94rem;
    color: var(--ambient-fg);
  }
  .warn {
    background: rgba(185, 28, 28, 0.76);
    border-color: rgba(248, 113, 113, 0.78);
    color: var(--ambient-pure-white);
    font-weight: 700;
  }
  .mid {
    display: flex;
    flex-wrap: wrap;
    gap: 0.9rem;
    align-items: center;
    margin: auto 0 0.8rem;
  }
  .pill {
    background: rgba(11, 17, 32, 0.46);
    backdrop-filter: blur(14px);
    border: 1px solid rgba(56, 189, 248, 0.38);
    border-radius: 14px;
    padding: 0.7rem 1.25rem;
    font-size: clamp(1rem, 1.45vw, 1.22rem);
    font-weight: 600;
    color: var(--ambient-fg);
    max-width: 48vw;
  }
  .pill.media { border-color: rgba(167, 139, 250, 0.55); }
  .pill.energy { border-color: rgba(52, 211, 153, 0.5); }
  .pill.alert {
    border-color: rgba(251, 191, 36, 0.65);
    background: rgba(120, 53, 15, 0.52);
  }
  .pill.alert.critical {
    border-color: rgba(248, 113, 113, 0.78);
    background: rgba(127, 29, 29, 0.62);
  }
  .insights {
    display: grid;
    grid-template-columns: minmax(0, 760px);
    gap: 1rem;
    margin-top: auto;
    margin-bottom: 0.45rem;
  }
  .insights.split { grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr); }
  .card {
    position: relative;
    overflow: hidden;
    background: linear-gradient(155deg, rgba(15, 23, 42, 0.66), rgba(11, 17, 32, 0.52));
    backdrop-filter: blur(20px) saturate(1.3);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 20px;
    padding: 1.05rem 1.35rem;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.34), inset 0 1px 0 rgba(255, 255, 255, 0.14);
  }
  .card.urgent { background: linear-gradient(155deg, rgba(69, 10, 10, 0.68), rgba(28, 12, 18, 0.56)); border-color: rgba(248, 113, 113, 0.52); }
  .snap-thumb { width: 92px; height: 68px; border-radius: 10px; object-fit: cover; flex-shrink: 0; border: 1px solid rgba(255, 255, 255, 0.18); }
  .live-track { position: absolute; left: 0; right: 0; bottom: 0; height: 3px; background: rgba(255, 255, 255, 0.1); }
  .live-fill { height: 100%; background: var(--ambient-accent); transition: width 0.6s ease; }
  .rot-dots { display: flex; gap: 5px; margin-top: 0.45rem; align-items: center; }
  .rot-dot { width: 5px; height: 4px; border-radius: 999px; background: rgba(255, 255, 255, 0.28); }
  .rot-dot.active { width: 14px; background: var(--ambient-accent); }
  .card-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
  }
  .card-body { flex: 1; min-width: 0; }
  .qr-box {
    flex-shrink: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.2rem;
  }
  .qr-img {
    width: 68px;
    height: 68px;
    border-radius: 8px;
    background: var(--ambient-pure-white);
    padding: 2px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.35);
    image-rendering: pixelated;
  }
  .qr-lbl {
    font-size: 0.62rem;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: rgba(226, 232, 240, 0.72);
    font-weight: 700;
  }
  .cat {
    font-size: 0.78rem;
    letter-spacing: 0.08em;
    font-weight: 800;
    text-transform: uppercase;
    font-family: ui-monospace, monospace;
  }
  .ctitle {
    font-size: clamp(1.12rem, 1.65vw, 1.5rem);
    font-weight: 700;
    margin: 0.35rem 0 0.3rem;
    color: var(--ambient-pure-white);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .csub {
    font-size: clamp(0.9rem, 1.15vw, 1.06rem);
    color: rgba(226, 232, 240, 0.88);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .media-hero {
    display: flex;
    align-items: center;
    gap: 2.4rem;
    margin: auto 0;
    background: rgba(11, 17, 32, 0.56);
    backdrop-filter: blur(22px);
    border: 1.2px solid rgba(167, 139, 250, 0.48);
    border-radius: 26px;
    padding: 2rem 2.4rem;
    max-width: 82vw;
    box-shadow: 0 24px 64px rgba(0, 0, 0, 0.5);
  }
  .media-hero.is-paused {
    border-color: rgba(251, 191, 36, 0.45);
  }
  .media-art {
    width: clamp(150px, 16vw, 230px);
    height: clamp(150px, 21vw, 290px);
    border-radius: 18px;
    object-fit: cover;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.62);
    flex-shrink: 0;
  }
  .media-meta { flex: 1; min-width: 0; }
  .media-badges {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.6rem;
    margin-bottom: 0.6rem;
  }
  .media-src {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.82rem;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: var(--ambient-media);
    background: rgba(167, 139, 250, 0.16);
    border: 1px solid rgba(167, 139, 250, 0.35);
    border-radius: 999px;
    padding: 0.24rem 0.78rem;
    font-weight: 700;
  }
  .media-status {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-weight: 700;
    border-radius: 999px;
    padding: 0.24rem 0.78rem;
    border: 1px solid rgba(255, 255, 255, 0.16);
  }
  .media-status.playing {
    color: var(--ambient-ok);
    background: rgba(52, 211, 153, 0.16);
    border-color: rgba(52, 211, 153, 0.4);
  }
  .media-status.paused {
    color: var(--ambient-warn);
    background: rgba(251, 191, 36, 0.16);
    border-color: rgba(251, 191, 36, 0.42);
  }
  .status-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: currentColor;
  }
  .media-title {
    font-size: clamp(1.7rem, 3vw, 2.7rem);
    font-weight: 800;
    color: var(--ambient-pure-white);
    line-height: 1.12;
  }
  .media-sub {
    font-size: clamp(1.05rem, 1.5vw, 1.38rem);
    color: var(--ambient-fg-muted);
    margin-top: 0.45rem;
  }
  .media-progress { margin-top: 1.2rem; }
  .progress-wrap {
    height: 7px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.18);
    overflow: hidden;
  }
  .progress-fill {
    height: 100%;
    background: linear-gradient(90deg, var(--ambient-accent), var(--ambient-media));
    border-radius: 999px;
    transition: width 1s linear;
  }
  .progress-times {
    display: flex;
    justify-content: space-between;
    margin-top: 0.42rem;
    font-size: 0.85rem;
    font-variant-numeric: tabular-nums;
    color: var(--ambient-fg-muted);
    font-weight: 600;
  }
  .night-center { margin: auto; text-align: center; }
  .energy-grid {
    display: grid;
    grid-template-columns: 1.1fr 1.6fr;
    gap: 1.4rem;
    margin: auto 0;
  }
  .power-big {
    font-size: clamp(3rem, 5.8vw, 5rem);
    font-weight: 800;
    color: var(--ambient-ok);
    line-height: 1;
    margin: 0.5rem 0;
  }
  .list-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-top: 0.7rem;
  }
  .bottom {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    flex-wrap: wrap;
  }
  .kpi-groups {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    flex-wrap: wrap;
  }
  .kpis {
    display: flex;
    flex-wrap: wrap;
    gap: 0.55rem;
    align-items: center;
  }
  .kpi {
    background: rgba(11, 17, 32, 0.44);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 11px;
    padding: 0.4rem 0.85rem;
    font-size: 0.98rem;
    font-weight: 600;
    color: var(--ambient-fg);
    white-space: nowrap;
  }
  .kpi.pinned {
    border-color: rgba(56, 189, 248, 0.34);
    background: rgba(11, 17, 32, 0.52);
  }
  .credit {
    font-size: 0.8rem;
    color: rgba(226, 232, 240, 0.72);
    white-space: nowrap;
    text-shadow: 0 1px 6px rgba(0, 0, 0, 0.6);
  }
  @media (max-width: 900px) {
    .content { padding: 1.4rem; }
    .insights, .insights.wide, .energy-grid { grid-template-columns: 1fr; }
    .weather { max-width: 100%; text-align: left; }
    .chips { justify-content: flex-start; }
    .top, .media-hero { flex-direction: column; max-width: 100%; }
  }
`;
// \0@oxc-project+runtime@0.163.0/helpers/esm/decorate.js
function Z(e, t, n, r) {
	var i = arguments.length, a = i < 3 ? t : r === null ? r = Object.getOwnPropertyDescriptor(t, n) : r, o;
	if (typeof Reflect == "object" && typeof Reflect.decorate == "function") a = Reflect.decorate(e, t, n, r);
	else for (var s = e.length - 1; s >= 0; s--) (o = e[s]) && (a = (i < 3 ? o(a) : i > 3 ? o(t, n, a) : o(t, n)) || a);
	return i > 3 && a && Object.defineProperty(t, n, a), a;
}
// dashboard/src/ambient-card.ts
var rc, ic = "smarthome_tv_ambient_v1", ac = "faserf-ambient-ready", Q = (rc = class extends B {
	constructor(...e) {
		super(...e), this.panel = !1, this._cfg = {}, this._settings = {}, this._now = /* @__PURE__ */ new Date(), this._offline = !1, this._bgIdx = 0, this._showingA = !0, this._urlA = Y[0].url, this._urlB = "", this._deckIdx = 0, this._shift = {
			x: 0,
			y: 0
		}, this._integrationMediaEntities = [], this._snapshotWallpapers = [], this._manualPauseUntilMs = 0, this._timers = [], this._loadedOnce = !1, this._legacyPayloadUnsupported = !1, this._loadedWallpapers = /* @__PURE__ */ new Set(), this._failedVideoUrls = /* @__PURE__ */ new Set(), this._sessionStartedMs = Date.now(), this._wallpaperReady = !1, this._readyDispatched = !1, this._onOfflineChange = (e) => {
			let t = e.detail;
			this._offline = t?.offline ?? so(this.hass, window);
		}, this._onSpatialChange = (e) => {
			let t = e.detail;
			this._spatialBridge = t ?? window.__faserfSpatialDepth;
		}, this._onStepEvent = (e) => {
			let t = e.detail?.dir ?? 1;
			this._stepSpotlight(t);
		}, this._onKeyDown = (e) => {
			if (e.key === "ArrowRight") e.preventDefault(), this._stepSpotlight(1);
			else if (e.key === "ArrowLeft") e.preventDefault(), this._stepSpotlight(-1);
			else if (e.key === "Enter") {
				let t = this._serverSnapshot?.spotlight_stage?.primary_card;
				t?.id && (t.kind === "notification" || t.kind === "camera_alert") && (e.preventDefault(), this.hass?.callWS({
					type: "smarthome_launcher/ambient_action",
					action: "dismiss",
					id: t.id
				}));
			}
		}, this._onCycle = (e) => {
			let t = e.detail?.dir ?? 1, n = this._manualScenario && q.includes(this._manualScenario) ? q.indexOf(this._manualScenario) : -1;
			this._manualScenario = q[(n + t + q.length) % q.length];
		};
	}
	_stepSpotlight(e) {
		this._deckIdx = Math.max(0, this._deckIdx + e), this._manualPauseUntilMs = Date.now() + 2e4;
	}
	setConfig(e) {
		this._cfg = { ...e ?? {} }, this._bgIdx = 0;
		let t = this._pool();
		t[0]?.url && (this._urlA = t[0].url, this._showingA = !0, this._ensureWallpaperLoaded(this._urlA)), this._resetDynamicTimers();
	}
	getCardSize() {
		return this._isKiosk() ? 10 : 6;
	}
	connectedCallback() {
		super.connectedCallback(), this._offline = so(this.hass, window), this._hydrateCache(), this._syncKioskClass(), this._shouldHideChrome() && (this._releaseChrome = nr(document)), window.addEventListener(no, this._onOfflineChange), window.addEventListener(ls, this._onSpatialChange), window.__faserfSpatialDepth && (this._spatialBridge = window.__faserfSpatialDepth), window.addEventListener("smarthome-tv-cycle-scenario", this._onCycle), window.addEventListener("hermes-tv-cycle-scenario", this._onCycle), window.addEventListener("faserf-ambient-step", this._onStepEvent), window.addEventListener("keydown", this._onKeyDown), this._timers.push(window.setInterval(() => {
			this._now = /* @__PURE__ */ new Date();
		}, 1e3), window.setInterval(() => {
			Date.now() < this._manualPauseUntilMs || (this._deckIdx += 1);
		}, 18e3), window.setInterval(() => {
			(this._payload?.settings?.oled_shift ?? !0) && (this._shift = {
				x: Math.round((Math.random() - .5) * 10),
				y: Math.round((Math.random() - .5) * 6)
			});
		}, 6e4)), this._resetDynamicTimers(), this._ensureWallpaperLoaded(this._urlA), this.hass && !this._loadedOnce && this._fetchPayload();
	}
	disconnectedCallback() {
		super.disconnectedCallback(), window.removeEventListener(no, this._onOfflineChange), window.removeEventListener(ls, this._onSpatialChange), window.removeEventListener("smarthome-tv-cycle-scenario", this._onCycle), window.removeEventListener("hermes-tv-cycle-scenario", this._onCycle), window.removeEventListener("faserf-ambient-step", this._onStepEvent), window.removeEventListener("keydown", this._onKeyDown), this._timers.forEach((e) => window.clearInterval(e)), this._timers = [], this._clearDynamicTimers(), this._releaseChrome?.(), this._releaseChrome = void 0;
	}
	updated(e) {
		super.updated(e), this._syncKioskClass(), e.has("hass") && this.hass && !this._loadedOnce && !this._isOffline() && this._fetchPayload(), e.has("panel") && (this._shouldHideChrome() && !this._releaseChrome ? this._releaseChrome = nr(document) : !this._shouldHideChrome() && this._releaseChrome && (this._releaseChrome(), this._releaseChrome = void 0));
		let t = this._showingA ? this._urlA : this._urlB;
		t && this._ensureWallpaperLoaded(t), this._maybeMarkReady();
	}
	willUpdate(e) {
		super.willUpdate(e);
		let t = !this._isOffline() && this.hass ? this.hass : void 0;
		(t || !this._lastSnapshot) && (this._lastSnapshot = ns(this._cfg, t, this._now, this._manualScenario, this._integrationMediaEntities), t && this._persistCache());
	}
	_isKiosk() {
		let e = typeof window < "u" ? window.location?.search ?? "" : "";
		return this.panel || co(e) || un(this);
	}
	_shouldHideChrome() {
		return !W(typeof window < "u" ? window.location?.search ?? "" : "") && this._isKiosk();
	}
	_syncKioskClass() {
		let e = this._isKiosk() && !W(window.location?.search ?? "");
		this.classList.toggle("kiosk", e);
	}
	_isOffline() {
		return this._offline || so(this.hass, window);
	}
	_dimOpacity() {
		if (this._cfg.dim_level !== void 0) {
			let e = Number(this._cfg.dim_level);
			if (!Number.isNaN(e)) return Math.min(.95, Math.max(0, e > 1 ? e / 100 : e));
		}
		return this._settings.dim_level === void 0 ? this._payload?.settings?.dim_percent === void 0 ? .14 : Math.min(.65, Math.max(.08, this._payload.settings.dim_percent / 100)) * .42 : Math.min(.95, Math.max(0, Number(this._settings.dim_level) || 0));
	}
	_pool() {
		let e = ts(this._cfg.wallpapers, this._settings.custom_url, this._snapshotWallpapers, this._payload?.wallpapers);
		return this._isLiveTimedOut() || this._settings.wallpaper_type !== "live" ? or(e) : e;
	}
	_isLiveTimedOut() {
		let e = Number(this._settings.live_wallpaper_timeout_minutes ?? 15);
		return e > 0 && Date.now() - this._sessionStartedMs >= e * 6e4;
	}
	_clearDynamicTimers() {
		this._refreshTimer !== void 0 && window.clearInterval(this._refreshTimer), this._wallpaperTimer !== void 0 && window.clearInterval(this._wallpaperTimer), this._refreshTimer = this._wallpaperTimer = void 0, this._activeRefreshSec = this._activeWpSec = void 0;
	}
	_resetDynamicTimers() {
		if (!this.isConnected) return this._clearDynamicTimers();
		let e = Math.max(10, Number(this._cfg.refresh_sec ?? 45) || 45);
		(this._refreshTimer === void 0 || e !== this._activeRefreshSec) && (this._refreshTimer !== void 0 && window.clearInterval(this._refreshTimer), this._activeRefreshSec = e, this._refreshTimer = window.setInterval(() => !this._isOffline() && void this._fetchPayload(), e * 1e3));
		let t = Math.max(10, Number(this._cfg.wallpaper_interval_sec ?? this._settings.interval_seconds ?? this._payload?.settings?.interval_seconds ?? 60) || 60);
		(this._wallpaperTimer === void 0 || t !== this._activeWpSec) && (this._wallpaperTimer !== void 0 && window.clearInterval(this._wallpaperTimer), this._activeWpSec = t, this._wallpaperTimer = window.setInterval(() => this._rotateWallpaper(), t * 1e3));
	}
	_preload(e) {
		if (!e || typeof Image > "u") return;
		let t = new Image();
		t.onload = () => {
			this._loadedWallpapers.add(e);
		}, t.src = e;
	}
	_ensureWallpaperLoaded(e) {
		if (!e) return;
		if (this._loadedWallpapers.has(e) || typeof Image > "u") {
			this._wallpaperReady = !0, this._maybeMarkReady();
			return;
		}
		let t = new Image(), n = () => {
			this._loadedWallpapers.add(e), this._wallpaperReady = !0, this._maybeMarkReady();
		};
		t.onload = n, t.onerror = n, t.src = e, t.complete && n();
	}
	_maybeMarkReady() {
		!this._readyDispatched && this._wallpaperReady && this._lastSnapshot && (this._readyDispatched = !0, typeof window < "u" && (window.__faserfAmbientReady = !0, window.dispatchEvent(new CustomEvent(ac, { detail: {
			scenario: this._lastSnapshot.scenario,
			hasMedia: !!this._lastSnapshot.media
		} }))));
	}
	_rotateWallpaper() {
		let e = this._pool();
		if (e.length <= 1) return;
		this._bgIdx = (this._bgIdx + 1) % e.length;
		let t = e[this._bgIdx].url;
		this._preload(e[(this._bgIdx + 1) % e.length].url), this._showingA ? this._urlB = t : this._urlA = t, this._showingA = !this._showingA;
	}
	_hydrateCache() {
		try {
			let e = window.localStorage.getItem(ic);
			if (!e) return;
			let t = JSON.parse(e);
			t.settings && (this._settings = t.settings), t.payload?.ok && (this._payload = t.payload, t.payload.wallpapers?.[0]?.url && (this._urlA = t.payload.wallpapers[0].url), t.payload.wallpapers?.[1]?.url && this._preload(t.payload.wallpapers[1].url)), t.snapshot && !this._lastSnapshot && (this._lastSnapshot = t.snapshot), t.snapshotWallpapers?.length && (this._snapshotWallpapers = t.snapshotWallpapers), Array.isArray(t.mediaEntities) && (this._integrationMediaEntities = t.mediaEntities);
		} catch {}
	}
	_persistCache() {
		try {
			window.localStorage.setItem(ic, JSON.stringify({
				payload: this._payload,
				settings: this._settings,
				snapshot: this._lastSnapshot,
				snapshotWallpapers: this._snapshotWallpapers,
				mediaEntities: this._integrationMediaEntities
			}));
		} catch {}
	}
	async _fetchPayload() {
		if (!this.hass || this._isOffline()) return;
		this._loadedOnce = !0;
		let e = !1;
		try {
			let t = await this.hass.callWS({ type: "smarthome_launcher/ambient_snapshot" });
			t?.ok && (e = !0, this._serverSnapshot = t, t.settings && (this._settings = t.settings, this._integrationMediaEntities = [...t.settings.primary_media_player ? [t.settings.primary_media_player] : [], ...t.settings.linked_media_players ?? []], this._resetDynamicTimers()), t.wallpapers?.length && (this._snapshotWallpapers = t.wallpapers, this._urlA && this._urlA !== Y[0].url || (this._urlA = t.wallpapers[0].url, this._ensureWallpaperLoaded(this._urlA))));
		} catch {}
		if (!e) try {
			let e = await this.hass.callWS({ type: "smarthome_launcher/ambient_config" });
			e?.settings && (this._settings = e.settings, this._resetDynamicTimers());
		} catch {}
		if (!this._legacyPayloadUnsupported) try {
			let e = await this.hass.callWS({ type: "hermes_agent/tv_screensaver" });
			if (e?.ok) {
				this._payload = e;
				let t = e.wallpapers?.[0]?.url;
				t && (!this._urlA || this._urlA === Y[0].url) && (this._urlA = t), e.wallpapers?.[1]?.url && this._preload(e.wallpapers[1].url);
			}
		} catch (e) {
			e?.code === "unknown_command" && (this._legacyPayloadUnsupported = !0);
		}
		this._persistCache();
	}
	render() {
		let e = this._cfg.locale || this.hass?.language || (typeof navigator < "u" ? navigator.language : "") || "de", t = ao(e), n = (this._cfg.time_format ?? this._settings.time_format) === "12h", r = this._lastSnapshot ?? ns(this._cfg, this.hass, this._now, this._manualScenario, this._integrationMediaEntities), i = this._cfg.show_seconds ?? this._settings.show_seconds ?? this._payload?.settings?.show_seconds ?? !1, a = this._settings.show_weather ?? this._payload?.settings?.show_weather ?? !0, o = this._settings.show_energy ?? this._payload?.settings?.show_smarthome ?? !0, s = this._settings.show_media ?? this._payload?.settings?.show_media ?? !0, c = this._settings.energy_saver ?? this._payload?.settings?.energy_saver ?? !0, l = this._pool(), u = l[this._bgIdx % l.length], d = (Date.now() - this._sessionStartedMs) / 6e4, f = typeof document < "u" && document.hidden, p = ar(u, this._settings.wallpaper_type === "live", this._isLiveTimedOut(), this._failedVideoUrls, f), m = !c && !p && (this._payload?.settings?.ken_burns ?? !0) && r.scenario !== "night-clock", h = r.media?.backdrop || r.media?.picture, g = r.scenario === "media" && !!h, _ = this._serverSnapshot?.spotlight_stage, v = _?.items?.length ? _.items : rs(r, this._payload, t, this._cfg.commute_label), y = !!_?.has_pinned_alert, b = y ? _?.primary_card ?? v[0] : void 0, x = b ? v.filter((e) => e.id !== b.id && e.title !== b.title) : v, S = x.length > 0 ? this._deckIdx % x.length : 0, C = b ? x.length > 0 ? [b, x[S]] : [b] : x.length > 0 ? [x[S]] : [], { pinned: w, secondary: T } = is(r, this._payload, {
			showSmarthome: o,
			showMedia: s,
			isDe: t
		}), E = _?.status_pills?.length ? _.status_pills : [...w, ...T].slice(0, 3), D = sr(this._dimOpacity(), d, r.scenario === "night-clock"), O = typeof window < "u" && !!window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches, k = ec({
			configuredMode: this._cfg.spatial_depth_mode ?? this._settings.spatial_depth_mode ?? this._payload?.settings?.spatial_depth_mode,
			bridge: this._spatialBridge,
			scenario: r.scenario,
			dimOpacity: D,
			reducedMotion: O
		});
		return cs({
			snap: r,
			isDe: t,
			offline: this._isOffline(),
			hhmm: this._now.toLocaleTimeString(e, n ? {
				hour: "2-digit",
				minute: "2-digit",
				hour12: !0
			} : {
				hour: "2-digit",
				minute: "2-digit",
				hour12: !1,
				hourCycle: "h23"
			}),
			sec: `:${String(this._now.getSeconds()).padStart(2, "0")}`,
			showSeconds: i,
			dateStr: this._now.toLocaleDateString(e, {
				weekday: "long",
				day: "numeric",
				month: "long"
			}),
			showWeather: a,
			showMedia: s,
			bgA: g ? h : ir(u) ? u.poster_url || Y[0].url : this._urlA,
			bgB: g ? h : this._urlB,
			showingA: this._showingA,
			liveVideoUrl: p ? u?.url : void 0,
			livePosterUrl: p ? u?.poster_url || Y[0].url : void 0,
			onVideoError: () => {
				u?.url && (this._failedVideoUrls.add(u.url), this._rotateWallpaper());
			},
			kb: m,
			useMediaBg: g,
			dimOpacity: D,
			shift: this._shift,
			payload: this._payload,
			cards: C,
			hasPinnedAlert: y,
			rotationCount: x.length,
			rotationIndex: S,
			pinned: E.slice(0, 3),
			secSlice: [],
			creditText: [
				u?.reason,
				u?.title,
				u?.source
			].filter(Boolean).join(" • "),
			hourly: (this._payload?.hourly_forecast ?? []).slice(0, r.scenario === "morning" ? 5 : 4),
			spatialMode: k.mode,
			spatialIntensity: k.intensity
		});
	}
}, rc.styles = [nc, tc], rc);
Z([V({ attribute: !1 })], Q.prototype, "hass", void 0), Z([V({
	type: Boolean,
	reflect: !0
})], Q.prototype, "panel", void 0), Z([H()], Q.prototype, "_cfg", void 0), Z([H()], Q.prototype, "_settings", void 0), Z([H()], Q.prototype, "_payload", void 0), Z([H()], Q.prototype, "_now", void 0), Z([H()], Q.prototype, "_offline", void 0), Z([H()], Q.prototype, "_bgIdx", void 0), Z([H()], Q.prototype, "_showingA", void 0), Z([H()], Q.prototype, "_urlA", void 0), Z([H()], Q.prototype, "_urlB", void 0), Z([H()], Q.prototype, "_deckIdx", void 0), Z([H()], Q.prototype, "_shift", void 0), Z([H()], Q.prototype, "_manualScenario", void 0), Z([H()], Q.prototype, "_integrationMediaEntities", void 0), Z([H()], Q.prototype, "_snapshotWallpapers", void 0), Z([H()], Q.prototype, "_serverSnapshot", void 0), Z([H()], Q.prototype, "_spatialBridge", void 0), Z([H()], Q.prototype, "_manualPauseUntilMs", void 0), Q = Z([dt("smarthome-launcher-ambient-card")], Q);
var oc = class extends Q {};
typeof customElements < "u" && !customElements.get("hermes-tv-ambient-card") && customElements.define("hermes-tv-ambient-card", oc);
// dashboard/src/remote-card.ts
var sc = class extends B {
	constructor(...e) {
		super(...e), this._cfg = { remote_entity: "" };
	}
	setConfig(e) {
		if (!e.remote_entity) throw Error("remote_entity is required");
		this._cfg = { ...e };
	}
	async _send(e) {
		this.hass && this._cfg.remote_entity && await this.hass.callService("remote", "send_command", {
			entity_id: this._cfg.remote_entity,
			command: e
		});
	}
	async _launch(e) {
		this.hass && (this._cfg.media_player_entity ? await this.hass.callService("media_player", "select_source", {
			entity_id: this._cfg.media_player_entity,
			source: e
		}) : await this.hass.callService("remote", "turn_on", {
			entity_id: this._cfg.remote_entity,
			activity: e
		}));
	}
	render() {
		return F`
      <div class="card">
        ${this._cfg.title ? F`<div class="title">${this._cfg.title}</div>` : ""}
        <div class="row">
          <button @click=${() => this._send("POWER")}>Power</button>
          <button @click=${() => this._send("HOME")}>Home</button>
          <button @click=${() => this._send("BACK")}>Back</button>
        </div>
        <div class="dpad">
          <div></div>
          <button @click=${() => this._send("DPAD_UP")}>▲</button>
          <div></div>
          <button @click=${() => this._send("DPAD_LEFT")}>◀</button>
          <button class="ok" @click=${() => this._send("DPAD_CENTER")}>OK</button>
          <button @click=${() => this._send("DPAD_RIGHT")}>▶</button>
          <div></div>
          <button @click=${() => this._send("DPAD_DOWN")}>▼</button>
          <div></div>
        </div>
        <div class="row">
          <button @click=${() => this._send("VOLUME_DOWN")}>Vol -</button>
          <button @click=${() => this._send("MUTE")}>Mute</button>
          <button @click=${() => this._send("VOLUME_UP")}>Vol +</button>
        </div>
        <div class="row">
          <button @click=${() => this._send("MEDIA_PREVIOUS")}>Prev</button>
          <button @click=${() => this._send("MEDIA_PLAY_PAUSE")}>Play/Pause</button>
          <button @click=${() => this._send("MEDIA_NEXT")}>Next</button>
        </div>
        ${this._cfg.apps?.length ? F`<div class="row">
              ${this._cfg.apps.map((e) => F`<button @click=${() => this._launch(e.package)}>${e.label}</button>`)}
            </div>` : ""}
      </div>
    `;
	}
}, $ = (sc.styles = o`
    :host {
      display: block;
    }
    .card {
      background: var(--ha-card-background, var(--faserf-surface));
      color: var(--faserf-text);
      border: 1px solid var(--faserf-border);
      border-radius: var(--faserf-radius-lg, 16px);
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .title {
      font-weight: 600;
      font-size: 1rem;
    }
    .dpad {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
      max-width: 240px;
      margin: 0 auto;
    }
    .row {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: center;
    }
    button {
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 10px;
      background: rgba(255, 255, 255, 0.06);
      color: inherit;
      padding: 10px 14px;
      cursor: pointer;
      font-weight: 500;
    }
    button:hover {
      background: rgba(255, 255, 255, 0.14);
    }
    .ok {
      background: var(--faserf-accent, var(--primary-color));
      color: var(--faserf-on-accent);
      border-color: transparent;
      font-weight: 700;
    }
  `, sc);
Z([V({ attribute: !1 })], $.prototype, "hass", void 0), Z([H()], $.prototype, "_cfg", void 0), $ = Z([dt("smarthome-launcher-remote-card")], $), window.customCards = window.customCards || [], window.customCards.push({
	type: "smarthome-launcher-ambient-card",
	name: "Smart Home Launcher Ambient Card",
	description: "Generic 10-foot ambient kiosk card with configurable entities and scenarios."
}, {
	type: "smarthome-launcher-remote-card",
	name: "Smart Home Launcher Remote Card",
	description: "Responsive D-Pad, media, volume, and app launcher remote card."
});
export { oc as HermesTvAmbientCard, Q as SmartHomeLauncherAmbientCard, $ as SmartHomeLauncherRemoteCard };
