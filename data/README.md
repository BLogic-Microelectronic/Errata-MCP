# Errata data

Licensed under [CC BY 4.0](LICENSE), except `espressif/`, which is
[CC BY-SA 4.0](espressif/LICENSE) because it summarises Espressif's CC BY-SA 4.0
errata documents (the code in this repository is Apache-2.0).

Layout: `data/<vendor>/<family>/*.yaml`. Each file declares `kind: errata` or
`kind: revision_map` and must validate against the schemas in [`../schema`](../schema).

Every record is a summary written in our own words, with a link to the vendor
document, its revision, its date and the section it comes from. Vendor text is
never copied. Values that could not be confirmed from the document are listed in
`unverified_fields`. Nothing here is guessed: if a value is not in a vendor
document, it is not in this directory.
