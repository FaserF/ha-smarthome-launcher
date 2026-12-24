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
var w = globalThis, T = (e) => e, E = w.trustedTypes, D = E ? E.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, O = "$lit$", k = `lit$${Math.random().toFixed(9).slice(2)}$`, ee = "?" + k, te = `<${ee}>`, A = document, j = () => A.createComment(""), M = (e) => e === null || typeof e != "object" && typeof e != "function", N = Array.isArray, ne = (e) => N(e) || typeof e?.[Symbol.iterator] == "function", re = "[ 	\n\f\r]", P = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, ie = /-->/g, ae = />/g, F = RegExp(`>|${re}(?:([^\\s"'>=/]+)(${re}*=${re}*(?:[^ 	
\r"'\`<>=]|("|')|))|$)`, "g"), oe = /'/g, se = /"/g, ce = /^(?:script|style|textarea|title)$/i, I = ((e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}))(1), L = Symbol.for("lit-noChange"), R = Symbol.for("lit-nothing"), le = /* @__PURE__ */ new WeakMap(), z = A.createTreeWalker(A, 129);
function ue(e, t) {
	if (!N(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return D === void 0 ? t : D.createHTML(t);
}
var de = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = P;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, (c = o.exec(n)) !== null);) u = o.lastIndex, o === P ? c[1] === "!--" ? o = ie : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = F) : (ce.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = F) : o = ae : o === F ? c[0] === ">" ? (o = i ?? P, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? F : c[3] === "\"" ? se : oe) : o === se || o === oe ? o = F : o === ie || o === ae ? o = P : (o = F, i = void 0);
		let d = o === F && e[t + 1].startsWith("/>") ? " " : "";
		a += o === P ? n + te : l >= 0 ? (r.push(s), n.slice(0, l) + O + n.slice(l) + k + d) : n + k + (l === -2 ? t : d);
	}
	return [ue(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, B = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = de(t, n);
		if (this.el = e.createElement(l, r), z.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = z.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(O)) {
					let t = u[o++], n = i.getAttribute(e).split(k), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? nt : r[1] === "?" ? rt : r[1] === "@" ? it : H
					}), i.removeAttribute(e);
				} else e.startsWith(k) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (ce.test(i.tagName)) {
					let e = i.textContent.split(k), t = e.length - 1;
					if (t > 0) {
						i.textContent = E ? E.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], j()), z.nextNode(), c.push({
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
function V(e, t, n = e, r) {
	if (t === L) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = M(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e))._$AT(e, n, r), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = V(e, i._$AS(e, t.values), i, r)), t;
}
var et = class {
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
		z.currentNode = r;
		let i = z.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new tt(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new at(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = z.nextNode(), a++);
		}
		return z.currentNode = A, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, tt = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = R, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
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
		e = V(this, e, t), M(e) ? e === R || e == null || e === "" ? (this._$AH !== R && this._$AR(), this._$AH = R) : e !== this._$AH && e !== L && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? ne(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== R && M(this._$AH) ? this._$AA.nextSibling.data = e : this.T(A.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = B.createElement(ue(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new et(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = le.get(e.strings);
		return t === void 0 && le.set(e.strings, t = new B(e)), t;
	}
	k(t) {
		N(this._$AH) || (this._$AH = [], this._$AR());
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
}, H = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = R, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = R;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = V(this, e, t, 0), (a = !M(e) || e !== this._$AH && e !== L) && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) (s = V(this, r[n + o], t, o)) === L && (s = this._$AH[o]), a ||= !M(s) || s !== this._$AH[o], s === R ? e = R : e !== R && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === R ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, nt = class extends H {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === R ? void 0 : e;
	}
}, rt = class extends H {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== R);
	}
}, it = class extends H {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = V(this, e, t, 0) ?? R) === L) return;
		let n = this._$AH, r = e === R && n !== R || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== R && (n === R || r);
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
		V(this, e);
	}
};
(0, w.litHtmlPolyfillSupport)?.(B, tt), (w.litHtmlVersions ??= []).push("3.3.3");
var ot = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new tt(t.insertBefore(j(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, st = globalThis, U = class extends C {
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
		return L;
	}
};
U._$litElement$ = !0, U.finalized = !0, st.litElementHydrateSupport?.({ LitElement: U }), (0, st.litElementPolyfillSupport)?.({ LitElement: U }), (st.litElementVersions ??= []).push("4.2.2");
// ../../repo-template/frontend-template/node_modules/@lit/reactive-element/decorators/custom-element.js
var ct = (e) => (t, n) => {
	n === void 0 ? customElements.define(e, t) : n.addInitializer(() => {
		customElements.define(e, t);
	});
}, lt = {
	attribute: !0,
	type: String,
	converter: b,
	reflect: !1,
	hasChanged: x
}, ut = (e = lt, t, n) => {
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
function W(e) {
	return (t, n) => typeof n == "object" ? ut(e, t, n) : ((e, t, n) => {
		let r = t.hasOwnProperty(n);
		return t.constructor.createProperty(n, e), r ? Object.getOwnPropertyDescriptor(t, n) : void 0;
	})(e, t, n);
}
// ../../repo-template/frontend-template/node_modules/@lit/reactive-element/decorators/state.js
function G(e) {
	return W({
		...e,
		state: !0,
		attribute: !1
	});
}
// dashboard/src/ambient-chrome.ts
var dt = "smarthome-tv-kiosk-css", en = "\n  app-header,\n  ha-top-app-bar-fixed,\n  .header,\n  sl-tab-group,\n  hui-sections-view::part(header),\n  notification-manager,\n  ha-toast,\n  mwc-snackbar,\n  ha-connection-status,\n  ha-notification-manager {\n    display: none !important;\n    height: 0 !important;\n    min-height: 0 !important;\n    max-height: 0 !important;\n    opacity: 0 !important;\n    visibility: hidden !important;\n    pointer-events: none !important;\n  }\n  body,\n  home-assistant {\n    background: oklch(0.11 0.02 260) !important;\n  }\n", tn = "\n  :host {\n    --header-height: 0px !important;\n    --mdc-top-app-bar-height: 0px !important;\n  }\n  app-header,\n  ha-top-app-bar-fixed,\n  .header,\n  sl-tab-group,\n  hui-sections-view::part(header),\n  notification-manager,\n  ha-toast,\n  mwc-snackbar,\n  ha-connection-status,\n  ha-notification-manager {\n    display: none !important;\n    height: 0 !important;\n    min-height: 0 !important;\n    max-height: 0 !important;\n    opacity: 0 !important;\n    visibility: hidden !important;\n    pointer-events: none !important;\n  }\n  #view,\n  .view-container {\n    min-height: 100vh !important;\n    height: 100vh !important;\n    padding-top: 0 !important;\n    margin-top: 0 !important;\n  }\n  home-assistant,\n  home-assistant-main,\n  ha-panel-lovelace,\n  hui-root {\n    background: oklch(0.11 0.02 260) !important;\n  }\n", nn = [
	"home-assistant",
	"home-assistant-main",
	"ha-panel-lovelace",
	"hui-root",
	"notification-manager",
	"ha-notification-manager"
], K = /* @__PURE__ */ new Map(), rn = 0;
function q(e = typeof window < "u" ? window.location?.search ?? "" : "") {
	if (!e) return !1;
	try {
		let t = new URLSearchParams(e);
		return t.has("edit") ? t.get("edit") !== "0" : !1;
	} catch {
		return e.includes("edit=1");
	}
}
function an(e) {
	return e.nodeType === 9;
}
function on(e) {
	return !!(e && e.nodeType === 11 && "host" in e);
}
function sn(e) {
	let t = e, n = 0;
	for (; t && n < 16;) {
		if (t.nodeType === 1) {
			let e = t.tagName.toLowerCase();
			if (e === "hui-panel-view") return !0;
			if (e === "hui-sections-view" || e === "hui-masonry-view") return !1;
		}
		let e = t.getRootNode?.();
		t = on(e) ? e.host : t.parentNode, n += 1;
	}
	return !1;
}
function cn(e, t) {
	try {
		let n = e.querySelector(`#${dt}`);
		if (n && n.tagName.toLowerCase() === "style") {
			K.set(e, n);
			return;
		}
		let r = an(e), i = (r ? e : e.ownerDocument ?? document).createElement("style");
		i.id = dt, i.textContent = t;
		let a = r ? e.head ?? e.documentElement : e;
		if (!a) return;
		a.appendChild(i), K.set(e, i);
	} catch {}
}
function ln(e, t, n) {
	if (!(n > 8 || t.has(e))) {
		t.add(e), an(e) ? cn(e, en) : cn(e, tn);
		for (let r of nn) {
			let i;
			try {
				i = e.querySelectorAll(r);
			} catch {
				continue;
			}
			for (let e of Array.from(i)) e.shadowRoot && ln(e.shadowRoot, t, n + 1);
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
			for (let e of Array.from(i)) e.shadowRoot && ln(e.shadowRoot, t, n + 1);
		}
	}
}
function un(e = document) {
	return q(e.defaultView?.location?.search ?? "") ? (er(), !1) : (ln(e, /* @__PURE__ */ new Set(), 0), !0);
}
function dn(e = document) {
	if (q(e.defaultView?.location?.search ?? "")) return () => {};
	rn += 1, un(e);
	let t = 0, n = window.setInterval(() => {
		t += 1, q(e.defaultView?.location?.search ?? "") ? (er(), window.clearInterval(n)) : (un(e), t >= 12 && window.clearInterval(n));
	}, 500), r;
	typeof MutationObserver < "u" && e.body && ((r = new MutationObserver(() => {
		q(e.defaultView?.location?.search ?? "") || un(e);
	})).observe(e.body, {
		childList: !0,
		subtree: !0
	}), window.setTimeout(() => r?.disconnect(), 1e4));
	let i = !1;
	return () => {
		i || (i = !0, window.clearInterval(n), r?.disconnect(), (rn = Math.max(0, rn - 1)) === 0 && er());
	};
}
function er() {
	for (let [, e] of K) try {
		e.remove();
	} catch {}
	K.clear();
	try {
		document.getElementById(dt)?.remove();
	} catch {}
}
// dashboard/src/ambient-scenarios.ts
var J = [
	"ambient",
	"media",
	"morning",
	"night-clock",
	"energy",
	"news"
], tr = {
	ambient: "AMBIENT",
	media: "MEDIA PLAYBACK",
	morning: "MORNING",
	"night-clock": "NIGHT CLOCK",
	energy: "ENERGY",
	news: "NEWS & BRIEFING"
}, nr = {
	ambient: "AMBIENT",
	media: "MEDIA PLAYBACK",
	morning: "MORGEN & PENDELN",
	"night-clock": "NACHTUHR",
	energy: "ENERGIE & HAUS",
	news: "NEWS & BRIEFING"
}, Y = /* @__PURE__ */ new Map();
function rr(e) {
	if (!e || !/^https?:\/\//i.test(e)) return "";
	let t = Y.get(e);
	if (t) return t;
	try {
		let t = globalThis, n = t.qrcode ?? t.__smarthomeQr;
		if (typeof n != "function") return "";
		let r = n(0, "M");
		r.addData(e), r.make();
		let i = r.createDataURL(3, 2);
		return Y.size > 40 && Y.clear(), Y.set(e, i), i;
	} catch {
		return "";
	}
}
function ir(e, t) {
	if (!e?.states || !t.length) return null;
	for (let n of t) {
		let t = e.states[n];
		if (t && (t.state === "playing" || t.state === "paused")) {
			let e = t.attributes ?? {}, r = String(e.media_title ?? e.friendly_name ?? n), i = typeof e.media_artist == "string" ? e.media_artist.trim() : "", a = [
				e.media_artist,
				e.media_series_title,
				e.media_album_name
			].filter((e) => typeof e == "string" && e.trim().length > 0), o = Number(e.media_duration ?? 0), s = Number(e.media_position ?? 0), c = o > 0 ? Math.min(100, Math.max(0, s / o * 100)) : 0, l = typeof e.entity_picture == "string" && e.entity_picture.trim() ? e.entity_picture : void 0;
			return {
				entity_id: n,
				title: r,
				artist: i,
				subtitle: a.join(" • ") || String(e.app_name ?? e.friendly_name ?? ""),
				source: String(e.app_name ?? e.friendly_name ?? n.replace("media_player.", "")),
				state: t.state,
				picture: l,
				progressPct: c
			};
		}
	}
	return null;
}
function ar(e, t = []) {
	if (!e?.states) return [];
	let n = new Set(t.map((e) => e.toLowerCase()));
	return Object.entries(e.states).filter(([t, r]) => !(!t.startsWith("light.") || r.state !== "on" || n.has(t.toLowerCase()) || function(e, t) {
		let n = e?.entities?.[t];
		return !!(n?.hidden || n?.hidden_by);
	}(e, t) || t.endsWith("_all") || t.includes("_segment_"))).map(([e, t]) => typeof t.attributes?.friendly_name == "string" ? t.attributes.friendly_name : e.replace("light.", ""));
}
var or = [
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
function sr(e) {
	let t = e.trim().toLowerCase();
	return or.some((e) => t.includes(e));
}
function cr(e, t) {
	let n = new Date(e);
	return n.getFullYear() === t.getFullYear() && n.getMonth() === t.getMonth() && n.getDate() === t.getDate();
}
function lr(e, t = !1, n = !1) {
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
function ur(e, t, n = /* @__PURE__ */ new Date(), r = !1) {
	if (!e?.states || !t.length) return [];
	let i = new Date(n);
	i.setDate(n.getDate() + 1);
	let a = n.getHours(), o = [];
	for (let s of t) {
		let t = e.states[s], c = t?.attributes?.message;
		if (!t || t.state === "unknown" || t.state === "unavailable" || typeof c != "string" || !c.trim()) continue;
		let l = c.trim(), { label: u, isAllDay: d, sortMs: f } = lr(typeof t.attributes?.start_time == "string" ? t.attributes.start_time : "", !!t.attributes?.all_day, r), p = sr(l);
		if (p && f !== 2 ** 53 - 1 && cr(f, n) && a >= 9) continue;
		let m = [typeof t.attributes?.description == "string" ? t.attributes.description.trim() : "", typeof t.attributes?.location == "string" ? t.attributes.location.trim() : ""].filter(Boolean).join(" · "), h = d ? r ? "KALENDER • GANZTÄGIG" : "CALENDAR • ALL DAY" : r ? "KALENDER" : "CALENDAR", g = [u || s.replace("calendar.", ""), m].filter(Boolean).join(" · "), _ = "oklch(0.76 0.14 295)";
		p && f !== 2 ** 53 - 1 && cr(f, n) && a < 9 ? (h = r ? "HEUTE FRÜH • ABFUHR" : "TODAY MORNING • PICKUP", g = r ? `Abholung heute Morgen · ${u}` : `Pickup this morning · ${u}`, _ = "oklch(0.72 0.18 45)") : p && f !== 2 ** 53 - 1 && cr(f, i) && a >= 17 && (h = r ? "MORGEN FRÜH • ABFUHR" : "TOMORROW • PICKUP", g = r ? `Tonne rausstellen · ${u}` : `Put bin out · ${u}`, _ = "oklch(0.76 0.16 55)"), o.push({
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
function dr(e) {
	return e.manual && e.manual !== "auto" && J.includes(e.manual) ? {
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
var ei = "faserf-ha-offline-change", ti = "HA startet neu / nicht erreichbar (letzter Stand)", ni = [
	{
		url: "https://images.unsplash.com/photo-1506744038136-46273834b3fb?auto=format&fit=crop&w=1920&q=85",
		title: "Yosemite Valley Mist",
		source: "Unsplash 4K"
	},
	{
		url: "https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?auto=format&fit=crop&w=1920&q=85",
		title: "Alpine Peaks",
		source: "Unsplash 4K"
	},
	{
		url: "https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=1920&q=85",
		title: "Orbital Earth Night",
		source: "NASA / Unsplash"
	}
], ri = {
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
function ii(e) {
	return (e ?? "").toLowerCase().startsWith("de");
}
function X(e, t) {
	if (!t || !e?.states) return;
	let n = e.states[t];
	return n && n.state !== "unknown" && n.state !== "unavailable" ? n.state : void 0;
}
function ai(e, t) {
	let n = X(e, t)?.toLowerCase();
	return n === "on" || n === "true" || n === "yes";
}
function oi(e, t) {
	return e?.connected === !1 || t?.__faserfHaOffline === !0;
}
function si(e = "") {
	if (!e) return !1;
	try {
		return new URLSearchParams(e).has("kiosk");
	} catch {
		return e.includes("kiosk");
	}
}
function ci(e, t, n) {
	if (n && n !== "auto") return n;
	let r = X(t, e.mode_helper_entity);
	if (r && r !== "auto") return r;
	if (e.mode && e.mode !== "auto") return e.mode;
}
function li(e, t, n) {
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
function ui(e) {
	return e?.length ? e.map((e) => typeof e == "string" ? {
		url: e,
		title: "",
		source: ""
	} : e).filter((e) => !!e.url) : [];
}
function di(e, t, n, r) {
	let i = ii(e.locale ?? t?.language), a = ir(t, e.media_entities ?? []), { warning: o, hasWarning: s } = li(t, e.warning_entity, i), c = e.power_entity ?? e.energy_entity, l = X(t, c), u = c ? String(t?.states[c]?.attributes?.unit_of_measurement ?? "W") : "W", d = l !== void 0 && !Number.isNaN(Number(l)) ? Math.round(Number(l)) : null, { scenario: f, isAuto: p } = dr({
		manual: ci(e, t, r),
		hasMedia: a !== null,
		hasWarning: s,
		hour: n.getHours(),
		powerWatts: d ?? 0
	}), m = e.weather_entity ? t?.states[e.weather_entity] : void 0, h;
	if (m && m.state !== "unknown" && m.state !== "unavailable") {
		let [t, n] = function(e, t) {
			let n = e ? ri[e] : void 0;
			return n ? [n[0], t ? n[1] : n[2]] : ["🌤️", e ?? ""];
		}(m.state, i), r = e.location_label ?? (typeof m.attributes?.friendly_name == "string" ? m.attributes.friendly_name : "");
		h = {
			temp: typeof m.attributes?.temperature == "number" || typeof m.attributes?.temperature == "string" ? m.attributes.temperature : void 0,
			state: m.state,
			condition: typeof m.attributes?.condition == "string" ? m.attributes.condition : void 0,
			icon: t,
			label: n,
			locationLabel: r
		};
	}
	let g = e.rain_entity ?? e.precipitation_entity, _ = X(t, g), v = g ? String(t?.states[g]?.attributes?.unit_of_measurement ?? "%") : "%", y = e.commute_entity ?? e.transit_entities?.[0], b = X(t, y)?.trim(), x = y ? String(t?.states[y]?.attributes?.unit_of_measurement ?? "").trim() : "", S = ai(t, e.commute_delay_entity), C = ai(t, e.commute_cancel_entity), w = e.commute_label?.trim() || (i ? "Pendeln" : "Commute"), T;
	if (b !== void 0 || S || C) {
		let e = b ? /^-?\d+([.,]\d+)?$/.test(b) ? Number(b.replace(",", ".")) <= 0 ? i ? `${w} jetzt!` : `${w} now!` : `${w} in ${Math.round(Number(b.replace(",", ".")))} ${x || "min"}` : `${w} ${b}` : C ? i ? `${w}: Ausfall` : `${w}: Cancelled` : i ? `${w}: Verspätung` : `${w}: Delayed`;
		T = {
			value: b ?? (C ? "Cancelled" : "Delayed"),
			unit: x,
			formatted: `${e}${b && C ? i ? " · Ausfall" : " · Cancelled" : b && S ? i ? " · Versp." : " · Delayed" : ""}`,
			delayed: S,
			cancelled: C
		};
	}
	let E = ur(t, e.calendar_entities ?? [], n, i), D = E[0], O = ar(t, e.excluded_lights ?? []);
	return {
		weather: h,
		rain: _ === void 0 ? void 0 : {
			value: _,
			unit: v
		},
		warning: o,
		hasWarning: s,
		commute: T,
		energy: l === void 0 ? void 0 : {
			value: l,
			unit: u,
			watts: d
		},
		media: a,
		calendar: D ? {
			title: D.title,
			startTime: D.subtitle
		} : void 0,
		calendarEvents: E,
		activeLights: O,
		lightsCount: O.length,
		scenario: f,
		isAuto: p,
		updatedAt: n.getTime()
	};
}
function ea(e, t, n, r) {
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
function ta(e, t, n) {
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
function na(e) {
	return I`
    <div class="media-hero">
      ${e.picture ? I`<img class="media-art" src=${e.picture} alt="" />` : R}
      <div class="media-meta">
        <div class="media-src">🎬 ${e.source}</div>
        <div class="media-title">${e.title}</div>
        ${e.subtitle ? I`<div class="media-sub">${e.subtitle}</div>` : R}
        ${e.progressPct > 0 ? I`<div class="progress-wrap">
              <div class="progress-fill" style=${`width:${e.progressPct}%`}></div>
            </div>` : R}
      </div>
    </div>
  `;
}
function ra(e, t) {
	let n = e.energy ? e.energy.watts !== null && e.energy.unit === "W" ? `${e.energy.watts} W` : `${e.energy.value} ${e.energy.unit}`.trim() : "—", r = t ? e.lightsCount === 1 ? "aktive Lampe" : "aktive Lampen" : e.lightsCount === 1 ? "active light" : "active lights";
	return I`
    <div class="energy-grid">
      <div class="card" style="border-color:rgba(52,211,153,.45)">
        <div class="cat" style="color:var(--ambient-ok)">⚡ ${t ? "ENERGIE LIVE" : "ENERGY LIVE"}</div>
        <div class="power-big">${n}</div>
        <div class="csub">${e.lightsCount} ${r}</div>
      </div>
      <div class="card" style="border-color:rgba(251,191,36,.4)">
        <div class="cat" style="color:var(--ambient-warn)">
          💡 ${t ? "AKTIVE LICHTER & GERÄTE" : "ACTIVE LIGHTS & DEVICES"}
        </div>
        <div class="list-pills">
          ${e.activeLights.length ? e.activeLights.slice(0, 10).map((e) => I`<span class="chip">${e}</span>`) : I`<span class="csub">
                ${t ? "Alle Lichter sind ausgeschaltet." : "All lights are turned off."}
              </span>`}
        </div>
      </div>
    </div>
  `;
}
function ia(e) {
	let { snap: t, showMedia: n, payload: r, cards: i } = e, a = r?.commute_status || t.commute?.formatted;
	return I`
    ${t.scenario === "morning" && a ? I`
          <div class="mid">
            <div class="pill">🚆 ${a}</div>
            ${n && t.media ? I`<div class="pill media">🎵 ${t.media.title}</div>` : R}
          </div>
        ` : n && t.media ? I`<div class="mid"><div class="pill media">🎵 ${t.media.title}</div></div>` : R}
    <div class="insights ${t.scenario === "news" ? "wide" : ""}">
      ${i.map((e) => {
		let t = rr(e.qr_url);
		return I`
          <div class="card" style=${`border-color:${e.accent_hex || "var(--ambient-accent)"}`}>
            <div class="card-row">
              <div class="card-body">
                <div class="cat" style=${`color:${e.accent_hex || "var(--ambient-accent)"}`}>
                  ${e.icon || "✨"} ${e.category}
                </div>
                <div class="ctitle">${e.title}</div>
                <div class="csub">${e.subtitle}</div>
              </div>
              ${t ? I`<div class="qr-box">
                    <img class="qr-img" src=${t} alt="QR" />
                    <span class="qr-lbl">Scan</span>
                  </div>` : R}
            </div>
          </div>
        `;
	})}
    </div>
  `;
}
function aa(e) {
	let { snap: t, isDe: n, offline: r, hhmm: i, sec: a, showSeconds: o, dateStr: s, showWeather: c, hourly: l, payload: u } = e, d = t.isAuto ? "AUTO" : n ? "MANUELL" : "MANUAL";
	return I`
    <div class="stage">
      <div
        class="bg ${e.showingA ? "show" : ""} ${e.kb ? "kb" : ""} ${e.useMediaBg ? "dim-art" : ""}"
        style=${`background-image:url('${e.bgA}')`}
      ></div>
      <div
        class="bg ${e.showingA ? "" : "show"} ${e.kb ? "kb" : ""} ${e.useMediaBg ? "dim-art" : ""}"
        style=${`background-image:url('${e.bgB}')`}
      ></div>
      <div class="vignette ${t.scenario === "night-clock" ? "night" : ""}"></div>
      <div class="dim" style=${`opacity:${e.dimOpacity}`}></div>

      <div class="content" style=${`transform:translate(${e.shift.x}px, ${e.shift.y}px)`}>
        <div class="top">
          <div>
            <div class="badge-row">
              <span class="mode-badge">
                ${d} • ${function(e, t) {
		return (t ? nr : tr)[e];
	}(t.scenario, n)}
              </span>
              ${r ? I`<span class="offline-pill" role="status" aria-live="polite">
                    <span class="offline-dot"></span>${ti}
                  </span>` : R}
            </div>
            ${t.scenario === "night-clock" ? R : I`
                  <div class="clock-wrap">
                    <span class="clock">${i}</span>
                    ${o ? I`<span class="sec">${a}</span>` : R}
                  </div>
                  <div class="date">${s}</div>
                `}
          </div>

          ${c && t.weather ? I`
                <div class="weather">
                  <div class="w-main">
                    ${t.weather.icon}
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
                    ${l.map((e) => I`<span class="chip">${e.time} ${e.icon} ${e.temp}</span>`)}
                    ${t.hasWarning && t.warning ? I`<span class="chip warn">⚠️ ${t.warning}</span>` : R}
                  </div>
                </div>
              ` : R}
        </div>

        ${t.scenario === "night-clock" ? I`
              <div class="night-center">
                <div class="clock hero">${i}</div>
                <div class="date">${s}</div>
              </div>
            ` : t.scenario === "media" && t.media ? na(t.media) : t.scenario === "energy" ? ra(t, n) : ia(e)}

        <div class="bottom">
          <div class="kpi-groups">
            <div class="kpis">${e.pinned.map((e) => I`<span class="kpi pinned">${e}</span>`)}</div>
            ${e.secSlice.length && t.scenario !== "night-clock" ? I`<div class="kpis">${e.secSlice.map((e) => I`<span class="kpi">${e}</span>`)}</div>` : R}
          </div>
          <div class="credit">${e.creditText}</div>
        </div>
      </div>
    </div>
  `;
}
// dashboard/src/ambient-styles.ts
var oa = o`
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
  .bg.kb { animation: kb 34s linear infinite alternate; }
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
  .insights {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 1.15rem;
    margin-top: auto;
    margin-bottom: 0.4rem;
  }
  .insights.wide { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .card {
    background: rgba(11, 17, 32, 0.44);
    backdrop-filter: blur(16px);
    border: 1.2px solid rgba(56, 189, 248, 0.38);
    border-radius: 18px;
    padding: 1.05rem 1.35rem;
  }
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
    gap: 2.2rem;
    margin: auto 0;
    background: rgba(11, 17, 32, 0.48);
    backdrop-filter: blur(18px);
    border: 1.2px solid rgba(167, 139, 250, 0.45);
    border-radius: 24px;
    padding: 1.8rem 2.2rem;
    max-width: 78vw;
  }
  .media-art {
    width: clamp(140px, 16vw, 220px);
    height: clamp(140px, 16vw, 220px);
    border-radius: 16px;
    object-fit: cover;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
    flex-shrink: 0;
  }
  .media-meta { flex: 1; min-width: 0; }
  .media-src {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: var(--ambient-media);
    font-weight: 700;
    margin-bottom: 0.45rem;
  }
  .media-title {
    font-size: clamp(1.6rem, 2.8vw, 2.5rem);
    font-weight: 800;
    color: var(--ambient-pure-white);
    line-height: 1.12;
  }
  .media-sub {
    font-size: clamp(1.05rem, 1.5vw, 1.35rem);
    color: var(--ambient-fg-muted);
    margin-top: 0.4rem;
  }
  .progress-wrap {
    height: 6px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.18);
    margin-top: 1.1rem;
    overflow: hidden;
  }
  .progress-fill {
    height: 100%;
    background: linear-gradient(90deg, var(--ambient-accent), var(--ambient-media));
    border-radius: 999px;
    transition: width 1s linear;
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
var sa, ca = "smarthome_tv_ambient_v1", Q = (sa = class extends U {
	constructor(...e) {
		super(...e), this.panel = !1, this._cfg = {}, this._settings = {}, this._now = /* @__PURE__ */ new Date(), this._offline = !1, this._bgIdx = 0, this._showingA = !0, this._urlA = ni[0].url, this._urlB = "", this._deckIdx = 0, this._secKpiPage = 0, this._shift = {
			x: 0,
			y: 0
		}, this._timers = [], this._loadedOnce = !1, this._legacyPayloadUnsupported = !1, this._onOfflineChange = (e) => {
			let t = e.detail;
			this._offline = t?.offline ?? oi(this.hass, window);
		}, this._onCycle = (e) => {
			let t = e.detail?.dir ?? 1, n = this._manualScenario && J.includes(this._manualScenario) ? J.indexOf(this._manualScenario) : -1;
			this._manualScenario = J[(n + t + J.length) % J.length];
		};
	}
	setConfig(e) {
		this._cfg = { ...e ?? {} }, this._bgIdx = 0;
		let t = this._pool();
		t[0]?.url && (this._urlA = t[0].url, this._showingA = !0), this._resetDynamicTimers();
	}
	getCardSize() {
		return this._isKiosk() ? 10 : 6;
	}
	connectedCallback() {
		super.connectedCallback(), this._offline = oi(this.hass, window), this._hydrateCache(), this._syncKioskClass(), this._shouldHideChrome() && (this._releaseChrome = dn(document)), window.addEventListener(ei, this._onOfflineChange), window.addEventListener("smarthome-tv-cycle-scenario", this._onCycle), window.addEventListener("hermes-tv-cycle-scenario", this._onCycle), this._timers.push(window.setInterval(() => {
			this._now = /* @__PURE__ */ new Date();
		}, 1e3), window.setInterval(() => {
			this._deckIdx += 2;
		}, 28e3), window.setInterval(() => {
			this._secKpiPage += 1;
		}, 15e3), window.setInterval(() => {
			(this._payload?.settings?.oled_shift ?? !0) && (this._shift = {
				x: Math.round((Math.random() - .5) * 10),
				y: Math.round((Math.random() - .5) * 6)
			});
		}, 6e4)), this._resetDynamicTimers(), this.hass && !this._loadedOnce && this._fetchPayload();
	}
	disconnectedCallback() {
		super.disconnectedCallback(), window.removeEventListener(ei, this._onOfflineChange), window.removeEventListener("smarthome-tv-cycle-scenario", this._onCycle), window.removeEventListener("hermes-tv-cycle-scenario", this._onCycle), this._timers.forEach((e) => window.clearInterval(e)), this._timers = [], this._refreshTimer !== void 0 && window.clearInterval(this._refreshTimer), this._wallpaperTimer !== void 0 && window.clearInterval(this._wallpaperTimer), this._refreshTimer = void 0, this._wallpaperTimer = void 0, this._releaseChrome?.(), this._releaseChrome = void 0;
	}
	updated(e) {
		super.updated(e), this._syncKioskClass(), e.has("hass") && this.hass && !this._loadedOnce && !this._isOffline() && this._fetchPayload(), e.has("panel") && (this._shouldHideChrome() && !this._releaseChrome ? this._releaseChrome = dn(document) : !this._shouldHideChrome() && this._releaseChrome && (this._releaseChrome(), this._releaseChrome = void 0));
	}
	willUpdate(e) {
		super.willUpdate(e), !this._isOffline() && this.hass ? (this._lastSnapshot = di(this._cfg, this.hass, this._now, this._manualScenario), this._persistCache()) : this._lastSnapshot ||= di(this._cfg, void 0, this._now, this._manualScenario);
	}
	_isKiosk() {
		let e = typeof window < "u" ? window.location?.search ?? "" : "";
		return this.panel || si(e) || sn(this);
	}
	_shouldHideChrome() {
		return !q(typeof window < "u" ? window.location?.search ?? "" : "") && this._isKiosk();
	}
	_syncKioskClass() {
		let e = this._isKiosk() && !q(window.location?.search ?? "");
		this.classList.toggle("kiosk", e);
	}
	_isOffline() {
		return this._offline || oi(this.hass, window);
	}
	_dimOpacity() {
		if (this._cfg.dim_level !== void 0) {
			let e = Number(this._cfg.dim_level);
			if (!Number.isNaN(e)) return Math.min(.95, Math.max(0, e > 1 ? e / 100 : e));
		}
		return this._settings.dim_level === void 0 ? this._payload?.settings?.dim_percent === void 0 ? .14 : Math.min(.65, Math.max(.08, this._payload.settings.dim_percent / 100)) * .42 : Math.min(.95, Math.max(0, Number(this._settings.dim_level) || 0));
	}
	_pool() {
		let e = ui(this._cfg.wallpapers);
		return e.length > 0 ? e : this._settings.custom_url ? [{
			url: this._settings.custom_url,
			title: "",
			source: "Custom"
		}] : this._payload?.wallpapers?.length ? this._payload.wallpapers : ni;
	}
	_resetDynamicTimers() {
		if (this._refreshTimer !== void 0 && window.clearInterval(this._refreshTimer), this._wallpaperTimer !== void 0 && window.clearInterval(this._wallpaperTimer), this._refreshTimer = void 0, this._wallpaperTimer = void 0, !this.isConnected) return;
		let e = Math.max(10, Number(this._cfg.refresh_sec ?? 45) || 45);
		this._refreshTimer = window.setInterval(() => {
			this._isOffline() || this._fetchPayload();
		}, e * 1e3);
		let t = Math.max(10, Number(this._cfg.wallpaper_interval_sec ?? this._settings.interval_seconds ?? this._payload?.settings?.interval_seconds ?? 60) || 60);
		this._wallpaperTimer = window.setInterval(() => {
			this._rotateWallpaper();
		}, t * 1e3);
	}
	_preload(e) {
		if (!e || typeof Image > "u") return;
		let t = new Image();
		t.src = e;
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
			let e = window.localStorage.getItem(ca);
			if (!e) return;
			let t = JSON.parse(e);
			t.settings && (this._settings = t.settings), t.payload?.ok && (this._payload = t.payload, t.payload.wallpapers?.[0]?.url && (this._urlA = t.payload.wallpapers[0].url), t.payload.wallpapers?.[1]?.url && this._preload(t.payload.wallpapers[1].url)), t.snapshot && !this._lastSnapshot && (this._lastSnapshot = t.snapshot);
		} catch {}
	}
	_persistCache() {
		try {
			let e = {
				payload: this._payload,
				settings: this._settings,
				snapshot: this._lastSnapshot
			};
			window.localStorage.setItem(ca, JSON.stringify(e));
		} catch {}
	}
	async _fetchPayload() {
		if (this.hass && !this._isOffline()) {
			this._loadedOnce = !0;
			try {
				let e = await this.hass.callWS({ type: "smarthome_launcher/ambient_config" });
				e?.settings && (this._settings = e.settings, this._resetDynamicTimers());
			} catch {}
			if (!this._legacyPayloadUnsupported) try {
				let e = await this.hass.callWS({ type: "hermes_agent/tv_screensaver" });
				if (e?.ok) {
					this._payload = e;
					let t = e.wallpapers?.[0]?.url;
					t && (!this._urlA || this._urlA === ni[0].url) && (this._urlA = t), e.wallpapers?.[1]?.url && this._preload(e.wallpapers[1].url);
				}
			} catch (e) {
				e?.code === "unknown_command" && (this._legacyPayloadUnsupported = !0);
			}
			this._persistCache();
		}
	}
	render() {
		let e = this._cfg.locale || this.hass?.language || "de-DE", t = ii(e), n = this._lastSnapshot ?? di(this._cfg, this.hass, this._now, this._manualScenario), r = this._cfg.show_seconds ?? this._settings.show_seconds ?? this._payload?.settings?.show_seconds ?? !1, i = this._settings.show_weather ?? this._payload?.settings?.show_weather ?? !0, a = this._settings.show_energy ?? this._payload?.settings?.show_smarthome ?? !0, o = this._settings.show_media ?? this._payload?.settings?.show_media ?? !0, s = this._settings.energy_saver ?? this._payload?.settings?.energy_saver ?? !0, c = this._pool(), l = c[this._bgIdx % c.length], u = !s && (this._payload?.settings?.ken_burns ?? !0) && n.scenario !== "night-clock", d = n.scenario === "media" && !!n.media?.picture, f = ea(n, this._payload, t, this._cfg.commute_label), p = n.scenario === "news" ? 3 : 2, m = Array.from({ length: Math.min(p, f.length) }, (e, t) => f[(this._deckIdx + t) % f.length]), { pinned: h, secondary: g } = ta(n, this._payload, {
			showSmarthome: a,
			showMedia: o,
			isDe: t
		}), _ = Math.max(1, Math.ceil(g.length / 3)), v = g.slice(this._secKpiPage % _ * 3, this._secKpiPage % _ * 3 + 3);
		return aa({
			snap: n,
			isDe: t,
			offline: this._isOffline(),
			hhmm: this._now.toLocaleTimeString(e, {
				hour: "2-digit",
				minute: "2-digit"
			}),
			sec: `:${String(this._now.getSeconds()).padStart(2, "0")}`,
			showSeconds: r,
			dateStr: this._now.toLocaleDateString(e, {
				weekday: "long",
				day: "numeric",
				month: "long",
				year: "numeric"
			}),
			showWeather: i,
			showMedia: o,
			bgA: d ? n.media.picture : this._urlA,
			bgB: d ? n.media.picture : this._urlB,
			showingA: this._showingA,
			kb: u,
			useMediaBg: d,
			dimOpacity: n.scenario === "night-clock" ? .58 : this._dimOpacity(),
			shift: this._shift,
			payload: this._payload,
			cards: m,
			pinned: h,
			secSlice: v,
			creditText: [
				l?.reason,
				l?.title,
				l?.source
			].filter(Boolean).join(" • "),
			hourly: (this._payload?.hourly_forecast ?? []).slice(0, n.scenario === "morning" ? 5 : 4)
		});
	}
}, sa.styles = oa, sa);
Z([W({ attribute: !1 })], Q.prototype, "hass", void 0), Z([W({
	type: Boolean,
	reflect: !0
})], Q.prototype, "panel", void 0), Z([G()], Q.prototype, "_cfg", void 0), Z([G()], Q.prototype, "_settings", void 0), Z([G()], Q.prototype, "_payload", void 0), Z([G()], Q.prototype, "_now", void 0), Z([G()], Q.prototype, "_offline", void 0), Z([G()], Q.prototype, "_bgIdx", void 0), Z([G()], Q.prototype, "_showingA", void 0), Z([G()], Q.prototype, "_urlA", void 0), Z([G()], Q.prototype, "_urlB", void 0), Z([G()], Q.prototype, "_deckIdx", void 0), Z([G()], Q.prototype, "_secKpiPage", void 0), Z([G()], Q.prototype, "_shift", void 0), Z([G()], Q.prototype, "_manualScenario", void 0), Q = Z([ct("smarthome-launcher-ambient-card")], Q);
var la = class extends Q {};
typeof customElements < "u" && !customElements.get("hermes-tv-ambient-card") && customElements.define("hermes-tv-ambient-card", la);
// dashboard/src/remote-card.ts
var ua = class extends U {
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
		return I`
      <div class="card">
        ${this._cfg.title ? I`<div class="title">${this._cfg.title}</div>` : ""}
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
        ${this._cfg.apps?.length ? I`<div class="row">
              ${this._cfg.apps.map((e) => I`<button @click=${() => this._launch(e.package)}>${e.label}</button>`)}
            </div>` : ""}
      </div>
    `;
	}
}, $ = (ua.styles = o`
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
  `, ua);
Z([W({ attribute: !1 })], $.prototype, "hass", void 0), Z([G()], $.prototype, "_cfg", void 0), $ = Z([ct("smarthome-launcher-remote-card")], $), window.customCards = window.customCards || [], window.customCards.push({
	type: "smarthome-launcher-ambient-card",
	name: "Smart Home Launcher Ambient Card",
	description: "Generic 10-foot ambient kiosk card with configurable entities and scenarios."
}, {
	type: "smarthome-launcher-remote-card",
	name: "Smart Home Launcher Remote Card",
	description: "Responsive D-Pad, media, volume, and app launcher remote card."
});
export { la as HermesTvAmbientCard, Q as SmartHomeLauncherAmbientCard, $ as SmartHomeLauncherRemoteCard };
