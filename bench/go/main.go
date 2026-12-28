// The same as bench/speed.bx, with golang.org/x/net: go run .
package main

import (
	"fmt"
	"time"

	"golang.org/x/net/idna"
	"golang.org/x/net/publicsuffix"
)

var plain = []string{"www.example.com", "orders.cafe.qc.ca", "api.montreal.example", "boutique-514.example.org"}
var capitals = []string{"WWW.Example.com", "Orders.Cafe.QC.ca", "API.Montreal.example", "Boutique-514.Example.org"}
var latin = []string{"café.example", "www.forêt-boréale.qc.ca", "crème-brûlée.example", "Île-Perrot.example"}
var others = []string{"пример.испытание", "東京のカフェ.example", "카페.한국", "παράδειγμα.δοκιμή", "مقهى.مثال", "उदाहरण.परीक्षा"}

var sink int

func show(what string, names []string, work func(string) (string, error)) {
	const calls = 40000
	least := time.Hour
	for turn := 0; turn < 12; turn++ {
		start := time.Now()
		for i := 0; i < calls; i++ {
			text, err := work(names[i%len(names)])
			if err != nil {
				panic(err)
			}
			sink += len(text)
		}
		least = min(least, time.Since(start))
	}
	fmt.Printf("%-22s %d ns\n", what, least.Nanoseconds()/calls)
}

func ascii(names []string) (out []string) {
	for _, name := range names {
		text, _ := idna.Lookup.ToASCII(name)
		out = append(out, text)
	}
	return
}

func main() {
	show("ascii/plain", plain, idna.Lookup.ToASCII)
	show("ascii/capitals", capitals, idna.Lookup.ToASCII)
	show("ascii/latin", latin, idna.Lookup.ToASCII)
	show("ascii/others", others, idna.Lookup.ToASCII)
	show("letters/latin", ascii(latin), idna.Lookup.ToUnicode)
	show("letters/others", ascii(others), idna.Lookup.ToUnicode)
	show("registrable", plain, publicsuffix.EffectiveTLDPlusOne)
}
