// ../../AegisBot/frontend/node_modules/@lit/reactive-element/css-tag.js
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
})(e) : e, { is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: ee, getOwnPropertySymbols: f, getPrototypeOf: p } = Object, m = globalThis, h = m.trustedTypes, g = h ? h.emptyScript : "", _ = m.reactiveElementPolyfillSupport, v = (e, t) => e, y = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? g : null;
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
}, b = (e, t) => !l(e, t), x = {
	attribute: !0,
	type: String,
	converter: y,
	reflect: !1,
	useDefault: !1,
	hasChanged: b
};
Symbol.metadata ??= Symbol("metadata"), m.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var S = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = x) {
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
		return this.elementProperties.get(e) ?? x;
	}
	static _$Ei() {
		if (this.hasOwnProperty(v("elementProperties"))) return;
		let e = p(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(v("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(v("properties"))) {
			let e = this.properties, t = [...ee(e), ...f(e)];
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
			let i = (n.converter?.toAttribute === void 0 ? y : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? y : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? b)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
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
S.elementStyles = [], S.shadowRootOptions = { mode: "open" }, S[v("elementProperties")] = /* @__PURE__ */ new Map(), S[v("finalized")] = /* @__PURE__ */ new Map(), _?.({ ReactiveElement: S }), (m.reactiveElementVersions ??= []).push("2.1.2");
// ../../AegisBot/frontend/node_modules/lit-html/lit-html.js
var C = globalThis, te = (e) => e, w = C.trustedTypes, ne = w ? w.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, re = "$lit$", T = `lit$${Math.random().toFixed(9).slice(2)}$`, E = "?" + T, ie = `<${E}>`, D = document, O = () => D.createComment(""), k = (e) => e === null || typeof e != "object" && typeof e != "function", A = Array.isArray, ae = (e) => A(e) || typeof e?.[Symbol.iterator] == "function", j = "[ 	\n\f\r]", M = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, oe = /-->/g, se = />/g, N = RegExp(`>|${j}(?:([^\\s"'>=/]+)(${j}*=${j}*(?:[^ 	
\r"'\`<>=]|("|')|))|$)`, "g"), ce = /'/g, le = /"/g, ue = /^(?:script|style|textarea|title)$/i, P = ((e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}))(1), F = Symbol.for("lit-noChange"), I = Symbol.for("lit-nothing"), de = /* @__PURE__ */ new WeakMap(), L = D.createTreeWalker(D, 129);
function R(e, t) {
	if (!A(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return ne === void 0 ? t : ne.createHTML(t);
}
var et = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = M;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, (c = o.exec(n)) !== null);) u = o.lastIndex, o === M ? c[1] === "!--" ? o = oe : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = N) : (ue.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = N) : o = se : o === N ? c[0] === ">" ? (o = i ?? M, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? N : c[3] === "\"" ? le : ce) : o === le || o === ce ? o = N : o === oe || o === se ? o = M : (o = N, i = void 0);
		let d = o === N && e[t + 1].startsWith("/>") ? " " : "";
		a += o === M ? n + ie : l >= 0 ? (r.push(s), n.slice(0, l) + re + n.slice(l) + T + d) : n + T + (l === -2 ? t : d);
	}
	return [R(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, z = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = et(t, n);
		if (this.el = e.createElement(l, r), L.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = L.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(re)) {
					let t = u[o++], n = i.getAttribute(e).split(T), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? nt : r[1] === "?" ? rt : r[1] === "@" ? it : H
					}), i.removeAttribute(e);
				} else e.startsWith(T) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (ue.test(i.tagName)) {
					let e = i.textContent.split(T), t = e.length - 1;
					if (t > 0) {
						i.textContent = w ? w.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], O()), L.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], O());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === E) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(T, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += T.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = D.createElement("template");
		return n.innerHTML = e, n;
	}
};
function B(e, t, n = e, r) {
	if (t === F) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = k(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e))._$AT(e, n, r), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = B(e, i._$AS(e, t.values), i, r)), t;
}
var tt = class {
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
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? D).importNode(t, !0);
		L.currentNode = r;
		let i = L.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new V(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new at(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = L.nextNode(), a++);
		}
		return L.currentNode = D, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, V = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = I, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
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
		e = B(this, e, t), k(e) ? e === I || e == null || e === "" ? (this._$AH !== I && this._$AR(), this._$AH = I) : e !== this._$AH && e !== F && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? ae(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== I && k(this._$AH) ? this._$AA.nextSibling.data = e : this.T(D.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = z.createElement(R(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new tt(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = de.get(e.strings);
		return t === void 0 && de.set(e.strings, t = new z(e)), t;
	}
	k(t) {
		A(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(O()), this.O(O()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = te(e).nextSibling;
			te(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, H = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = I, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = I;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = B(this, e, t, 0), (a = !k(e) || e !== this._$AH && e !== F) && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) (s = B(this, r[n + o], t, o)) === F && (s = this._$AH[o]), a ||= !k(s) || s !== this._$AH[o], s === I ? e = I : e !== I && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === I ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, nt = class extends H {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === I ? void 0 : e;
	}
}, rt = class extends H {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== I);
	}
}, it = class extends H {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = B(this, e, t, 0) ?? I) === F) return;
		let n = this._$AH, r = e === I && n !== I || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== I && (n === I || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, at = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		B(this, e);
	}
};
(0, C.litHtmlPolyfillSupport)?.(z, V), (C.litHtmlVersions ??= []).push("3.3.3");
var ot = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new V(t.insertBefore(O(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, U = globalThis, W = class extends S {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = ot(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return F;
	}
};
W._$litElement$ = !0, W.finalized = !0, U.litElementHydrateSupport?.({ LitElement: W }), (0, U.litElementPolyfillSupport)?.({ LitElement: W }), (U.litElementVersions ??= []).push("4.2.2");
// ../../AegisBot/frontend/node_modules/@lit/reactive-element/decorators/custom-element.js
var st = (e) => (t, n) => {
	n === void 0 ? customElements.define(e, t) : n.addInitializer(() => {
		customElements.define(e, t);
	});
}, ct = {
	attribute: !0,
	type: String,
	converter: y,
	reflect: !1,
	hasChanged: b
}, lt = (e = ct, t, n) => {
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
function G(e) {
	return (t, n) => typeof n == "object" ? lt(e, t, n) : ((e, t, n) => {
		let r = t.hasOwnProperty(n);
		return t.constructor.createProperty(n, e), r ? Object.getOwnPropertyDescriptor(t, n) : void 0;
	})(e, t, n);
}
// ../../AegisBot/frontend/node_modules/@lit/reactive-element/decorators/state.js
function K(e) {
	return G({
		...e,
		state: !0,
		attribute: !1
	});
}
// dashboard/src/ambient-scenarios.ts
var ut = [
	"ambient",
	"media",
	"morning",
	"night-clock",
	"energy",
	"news"
], dt = {
	ambient: "AMBIENT",
	media: "MEDIA",
	morning: "MORNING",
	"night-clock": "NIGHT",
	energy: "ENERGY",
	news: "NEWS"
};
function en(e, t) {
	if (!e || !t.length) return null;
	for (let n of t) {
		let t = e.states[n];
		if (t && (t.state === "playing" || t.state === "paused")) return {
			entity_id: n,
			title: String(t.attributes.media_title ?? t.attributes.friendly_name ?? n),
			artist: String(t.attributes.media_artist ?? ""),
			state: t.state,
			picture: typeof t.attributes.entity_picture == "string" ? t.attributes.entity_picture : void 0
		};
	}
	return null;
}
function tn(e, t = []) {
	if (!e) return [];
	let n = new Set(t.map((e) => e.toLowerCase()));
	return Object.entries(e.states).filter(([e, t]) => e.startsWith("light.") && t.state === "on" && !n.has(e.toLowerCase())).map(([, e]) => typeof e.attributes.friendly_name == "string" ? e.attributes.friendly_name : e.entity_id);
}
function nn(e) {
	return e.manual && ut.includes(e.manual) ? {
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
	} : e.hour >= 6 && e.hour < 10 ? {
		scenario: "morning",
		isAuto: !0
	} : {
		scenario: "ambient",
		isAuto: !0
	};
}
// dashboard/src/ambient-snapshot.ts
var rn = "faserf-ha-offline-change", an = "HA startet neu / nicht erreichbar (letzter Stand)";
function q(e, t) {
	if (!t || !e) return;
	let n = e.states[t];
	return n && n.state !== "unknown" && n.state !== "unavailable" ? n.state : void 0;
}
function on(e, t) {
	let n = q(e, t)?.toLowerCase();
	return n === "on" || n === "true" || n === "yes";
}
function J(e, t) {
	return e?.connected === !1 || t?.__faserfHaOffline === !0;
}
function sn(e = "") {
	if (!e) return !1;
	try {
		return new URLSearchParams(e).has("kiosk");
	} catch {
		return e.includes("kiosk");
	}
}
function cn(e, t) {
	let n = q(t, e.mode_helper_entity);
	if (n && n !== "auto") return n;
	if (e.mode && e.mode !== "auto") return e.mode;
}
function Y(e, t, n) {
	let r = en(t, e.media_entities ?? []), i = q(t, e.warning_entity), a = i?.toLowerCase(), o = !!(i && a !== "0" && a !== "none" && a !== "off"), { scenario: s } = nn({
		manual: cn(e, t),
		hasMedia: r !== null,
		hasWarning: o,
		hour: n.getHours()
	}), c = e.weather_entity ? t?.states[e.weather_entity] : void 0, l = c && c.state !== "unknown" && c.state !== "unavailable" ? {
		temp: typeof c.attributes?.temperature == "number" || typeof c.attributes?.temperature == "string" ? c.attributes.temperature : void 0,
		state: c.state,
		condition: typeof c.attributes?.condition == "string" ? c.attributes.condition : void 0
	} : void 0, u = e.rain_entity ?? e.precipitation_entity, d = q(t, u), ee = u ? String(t?.states[u]?.attributes?.unit_of_measurement ?? "%") : "%", f = e.power_entity ?? e.energy_entity, p = q(t, f), m = f ? String(t?.states[f]?.attributes?.unit_of_measurement ?? "W") : "W", h = e.commute_entity ?? e.transit_entities?.[0], g = q(t, h), _ = h ? String(t?.states[h]?.attributes?.unit_of_measurement ?? "") : "", v = on(t, e.commute_delay_entity), y = on(t, e.commute_cancel_entity), b = g !== void 0 || v || y ? {
		value: g ?? (y ? "Cancelled" : "Delayed"),
		unit: _,
		delayed: v,
		cancelled: y
	} : void 0, x;
	for (let n of e.calendar_entities ?? []) {
		let e = t?.states[n];
		if (!e || e.state === "unknown" || e.state === "unavailable") continue;
		let r = typeof e.attributes?.message == "string" ? e.attributes.message : void 0;
		if (e.state === "on" || r) {
			x = {
				title: r ?? String(e.attributes?.friendly_name ?? n),
				startTime: typeof e.attributes?.start_time == "string" ? e.attributes.start_time : void 0
			};
			break;
		}
	}
	return {
		weather: l,
		rain: d === void 0 ? void 0 : {
			value: d,
			unit: ee
		},
		warning: i,
		hasWarning: o,
		commute: b,
		energy: p === void 0 ? void 0 : {
			value: p,
			unit: m
		},
		media: r,
		calendar: x,
		lightsCount: tn(t, e.excluded_lights ?? []).length,
		scenario: s,
		updatedAt: n.getTime()
	};
}
// dashboard/src/ambient-styles.ts
var ln = o`
  :host {
    display: block;
    color: #f8fafc;
    font-family: "IBM Plex Sans", system-ui, -apple-system, sans-serif;
  }
  :host([panel]),
  :host(.kiosk) {
    min-height: 100vh;
    background: #020617;
  }
  .frame {
    position: relative;
    min-height: 280px;
    border-radius: 18px;
    overflow: hidden;
    padding: 20px 24px;
    background-color: #020617;
    background-image: linear-gradient(145deg, #0f172a 0%, #1e293b 60%, #0b1120 100%);
    background-size: cover;
    background-position: center;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 16px;
    box-sizing: border-box;
    transition: background-image 0.8s ease-in-out;
  }
  .frame.kiosk {
    min-height: 100vh;
    border-radius: 0;
    padding: clamp(24px, 4vw, 56px);
  }
  .scrim {
    position: absolute;
    inset: 0;
    background: linear-gradient(180deg, rgba(2, 6, 23, 0.35), rgba(2, 6, 23, 0.78));
    pointer-events: none;
  }
  .dim {
    position: absolute;
    inset: 0;
    background: #020617;
    pointer-events: none;
  }
  .row {
    position: relative;
    z-index: 1;
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 16px;
    flex-wrap: wrap;
  }
  .status-group {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    gap: 8px;
    flex-wrap: wrap;
  }
  .clock {
    font-size: clamp(2rem, 5vw, 3.6rem);
    font-weight: 700;
    line-height: 1;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
  }
  .frame.kiosk .clock {
    font-size: clamp(3.2rem, 8vw, 6.4rem);
  }
  .date {
    margin-top: 6px;
    opacity: 0.82;
    font-size: 0.95rem;
  }
  .frame.kiosk .date {
    font-size: clamp(1.1rem, 2vw, 1.5rem);
  }
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.14);
    font-size: 0.75rem;
    letter-spacing: 0.08em;
    font-weight: 600;
    backdrop-filter: blur(8px);
  }
  .offline-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 4px 12px;
    border-radius: 999px;
    background: rgba(15, 23, 42, 0.72);
    border: 1px solid rgba(251, 191, 36, 0.45);
    color: #fde68a;
    font-size: 0.75rem;
    font-weight: 500;
    letter-spacing: 0.01em;
    backdrop-filter: blur(10px);
  }
  .offline-dot {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: #fbbf24;
    box-shadow: 0 0 8px rgba(251, 191, 36, 0.8);
    animation: pulse-dot 2s ease-in-out infinite;
  }
  @keyframes pulse-dot {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.35; }
  }
  .chips {
    position: relative;
    z-index: 1;
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 10px;
  }
  .frame.kiosk .chips {
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 14px;
  }
  .chip {
    background: rgba(15, 23, 42, 0.62);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 10px 12px;
    backdrop-filter: blur(8px);
  }
  .chip-label {
    font-size: 0.72rem;
    opacity: 0.7;
    text-transform: uppercase;
    letter-spacing: 0.05em;
  }
  .chip-value {
    margin-top: 4px;
    font-size: 1rem;
    font-weight: 600;
  }
  .chip-sub {
    margin-top: 2px;
    font-size: 0.75rem;
    opacity: 0.82;
  }
  .warning {
    border-color: rgba(245, 158, 11, 0.7);
    background: rgba(120, 53, 15, 0.45);
  }
  .alert {
    border-color: rgba(239, 68, 68, 0.75);
    background: rgba(127, 29, 29, 0.48);
  }
`;
// \0@oxc-project+runtime@0.163.0/helpers/esm/decorate.js
function X(e, t, n, r) {
	var i = arguments.length, a = i < 3 ? t : r === null ? r = Object.getOwnPropertyDescriptor(t, n) : r, o;
	if (typeof Reflect == "object" && typeof Reflect.decorate == "function") a = Reflect.decorate(e, t, n, r);
	else for (var s = e.length - 1; s >= 0; s--) (o = e[s]) && (a = (i < 3 ? o(a) : i > 3 ? o(t, n, a) : o(t, n)) || a);
	return i > 3 && a && Object.defineProperty(t, n, a), a;
}
// dashboard/src/ambient-card.ts
var Z = class extends W {
	constructor(...e) {
		super(...e), this.panel = !1, this._cfg = {}, this._now = /* @__PURE__ */ new Date(), this._settings = {}, this._offline = !1, this._wallpaperIndex = 0, this._onOfflineChange = (e) => {
			let t = e.detail;
			this._offline = t?.offline ?? J(this.hass, window);
		};
	}
	setConfig(e) {
		this._cfg = { ...e }, this._wallpaperIndex = 0, this._resetTimers();
	}
	getCardSize() {
		return this._isKiosk() ? 10 : 4;
	}
	connectedCallback() {
		super.connectedCallback(), this._offline = J(this.hass, window), window.addEventListener(rn, this._onOfflineChange), this._clockTimer = window.setInterval(() => {
			this._now = /* @__PURE__ */ new Date();
		}, 1e3), this._resetTimers(), this._loadSettings();
	}
	disconnectedCallback() {
		super.disconnectedCallback(), window.removeEventListener(rn, this._onOfflineChange), this._clockTimer !== void 0 && window.clearInterval(this._clockTimer), this._refreshTimer !== void 0 && window.clearInterval(this._refreshTimer), this._wallpaperTimer !== void 0 && window.clearInterval(this._wallpaperTimer), this._clockTimer = void 0, this._refreshTimer = void 0, this._wallpaperTimer = void 0;
	}
	_resetTimers() {
		if (this._refreshTimer !== void 0 && window.clearInterval(this._refreshTimer), this._wallpaperTimer !== void 0 && window.clearInterval(this._wallpaperTimer), this._refreshTimer = void 0, this._wallpaperTimer = void 0, !this.isConnected) return;
		let e = Math.max(5, Number(this._cfg.refresh_sec ?? 30) || 30);
		if (this._refreshTimer = window.setInterval(() => {
			this._now = /* @__PURE__ */ new Date(), this._isOffline() || this._loadSettings();
		}, e * 1e3), this._getWallpapers().length > 1) {
			let e = Math.max(5, Number(this._cfg.wallpaper_interval_sec ?? this._settings.interval_seconds ?? 60) || 60);
			this._wallpaperTimer = window.setInterval(() => {
				let e = this._getWallpapers();
				e.length > 1 && (this._wallpaperIndex = (this._wallpaperIndex + 1) % e.length);
			}, e * 1e3);
		}
	}
	_getWallpapers() {
		return this._cfg.wallpapers?.length ? this._cfg.wallpapers : this._settings.custom_url ? [this._settings.custom_url] : [];
	}
	_isKiosk() {
		return this.panel || sn(window.location?.search ?? "");
	}
	_isOffline() {
		return this._offline || J(this.hass, window);
	}
	async _loadSettings() {
		if (this.hass && !this._isOffline()) try {
			let e = await this.hass.callWS({ type: "smarthome_launcher/ambient_config" });
			e?.settings && (this._settings = e.settings, this._resetTimers());
		} catch {}
	}
	willUpdate(e) {
		super.willUpdate(e), !this._isOffline() && this.hass ? this._lastSnapshot = Y(this._cfg, this.hass, this._now) : this._lastSnapshot ||= Y(this._cfg, void 0, this._now);
	}
	render() {
		let e = this._cfg.locale || this.hass?.language || "en", t = this._cfg.show_seconds ?? this._settings.show_seconds ?? !1, n = this._now.toLocaleTimeString(e, {
			hour: "2-digit",
			minute: "2-digit",
			...t ? { second: "2-digit" } : {}
		}), r = this._now.toLocaleDateString(e, {
			weekday: "long",
			day: "numeric",
			month: "long"
		}), i = this._isOffline(), a = this._lastSnapshot ?? Y(this._cfg, this.hass, this._now), o = this._isKiosk(), s = this._getWallpapers(), c = s.length ? s[this._wallpaperIndex % s.length] : void 0, l = this._cfg.dim_level ?? this._settings.dim_level ?? 0, u = Math.min(.95, Math.max(0, Number(l) || 0));
		return P`
      <div
        class="frame ${o ? "kiosk" : ""}"
        style=${c ? `background-image:url('${c}')` : ""}
      >
        <div class="scrim"></div>
        ${u > 0 ? P`<div class="dim" style=${`opacity:${u}`}></div>` : ""}
        <div class="row">
          <div>
            <div class="clock">${n}</div>
            <div class="date">${r}</div>
          </div>
          <div class="status-group">
            ${i ? P`<span class="offline-pill" role="status" aria-live="polite">
                  <span class="offline-dot"></span>${an}
                </span>` : ""}
            <span class="badge">${dt[a.scenario]}</span>
          </div>
        </div>

        <div class="chips">
          ${a.weather ? P`<div class="chip">
                <div class="chip-label">Weather</div>
                <div class="chip-value">
                  ${a.weather.temp === void 0 ? a.weather.state : `${a.weather.temp}°`}
                </div>
              </div>` : ""}
          ${a.rain ? P`<div class="chip">
                <div class="chip-label">Rain</div>
                <div class="chip-value">${a.rain.value} ${a.rain.unit}</div>
              </div>` : ""}
          ${a.hasWarning ? P`<div class="chip warning">
                <div class="chip-label">Warning</div>
                <div class="chip-value">Level ${a.warning}</div>
              </div>` : ""}
          ${a.commute ? P`<div
                class="chip ${a.commute.cancelled ? "alert" : a.commute.delayed ? "warning" : ""}"
              >
                <div class="chip-label">Commute</div>
                <div class="chip-value">
                  ${a.commute.value}${a.commute.unit ? ` ${a.commute.unit}` : ""}
                </div>
                ${a.commute.cancelled ? P`<div class="chip-sub">Cancellation</div>` : a.commute.delayed ? P`<div class="chip-sub">Delay</div>` : ""}
              </div>` : ""}
          ${a.media ? P`<div class="chip">
                <div class="chip-label">Now Playing</div>
                <div class="chip-value">${a.media.title}</div>
                ${a.media.artist ? P`<div class="chip-sub">${a.media.artist}</div>` : ""}
              </div>` : ""}
          ${a.calendar ? P`<div class="chip">
                <div class="chip-label">Calendar</div>
                <div class="chip-value">${a.calendar.title}</div>
              </div>` : ""}
          ${a.energy ? P`<div class="chip">
                <div class="chip-label">Energy</div>
                <div class="chip-value">${a.energy.value} ${a.energy.unit}</div>
              </div>` : ""}
          <div class="chip">
            <div class="chip-label">Lights On</div>
            <div class="chip-value">${a.lightsCount}</div>
          </div>
        </div>
      </div>
    `;
	}
}, Q = (Z.styles = ln, Z);
X([G({ attribute: !1 })], Q.prototype, "hass", void 0), X([G({
	type: Boolean,
	reflect: !0
})], Q.prototype, "panel", void 0), X([K()], Q.prototype, "_cfg", void 0), X([K()], Q.prototype, "_now", void 0), X([K()], Q.prototype, "_settings", void 0), X([K()], Q.prototype, "_offline", void 0), X([K()], Q.prototype, "_wallpaperIndex", void 0), Q = X([st("smarthome-launcher-ambient-card")], Q);
var un = class extends Q {};
typeof customElements < "u" && !customElements.get("hermes-tv-ambient-card") && customElements.define("hermes-tv-ambient-card", un);
// dashboard/src/remote-card.ts
var dn = class extends W {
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
		return P`
      <div class="card">
        ${this._cfg.title ? P`<div class="title">${this._cfg.title}</div>` : ""}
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
        ${this._cfg.apps?.length ? P`<div class="row">
              ${this._cfg.apps.map((e) => P`<button @click=${() => this._launch(e.package)}>${e.label}</button>`)}
            </div>` : ""}
      </div>
    `;
	}
}, $ = (dn.styles = o`
    :host {
      display: block;
    }
    .card {
      background: var(--ha-card-background, var(--card-background-color, #1e293b));
      border-radius: 16px;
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
      background: var(--primary-color, #38bdf8);
      color: #0b1120;
      border-color: transparent;
      font-weight: 700;
    }
  `, dn);
X([G({ attribute: !1 })], $.prototype, "hass", void 0), X([K()], $.prototype, "_cfg", void 0), $ = X([st("smarthome-launcher-remote-card")], $), window.customCards = window.customCards || [], window.customCards.push({
	type: "smarthome-launcher-ambient-card",
	name: "Smart Home Launcher Ambient Card",
	description: "Generic 10-foot ambient kiosk card with configurable entities and scenarios."
}, {
	type: "smarthome-launcher-remote-card",
	name: "Smart Home Launcher Remote Card",
	description: "Responsive D-Pad, media, volume, and app launcher remote card."
});
export { un as HermesTvAmbientCard, Q as SmartHomeLauncherAmbientCard, $ as SmartHomeLauncherRemoteCard };
