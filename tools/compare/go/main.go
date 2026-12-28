// What Go answers for each name of tests/data/names.txt, one line per name, its
// answers between tabs; `!` for a name it refuses.
//
//	go run . ../../../tests/data/names.txt > ../../../tests/data/go.txt
package main

import (
	"bufio"
	"fmt"
	"os"
	"strings"

	"golang.org/x/net/idna"
)

func main() {
	data, err := os.ReadFile(os.Args[1])
	if err != nil {
		panic(err)
	}
	any := idna.New(idna.MapForLookup(), idna.BidiRule(), idna.StrictDomainName(false), idna.CheckHyphens(false))
	old := idna.New(idna.MapForLookup(), idna.BidiRule(), idna.Transitional(true))
	dots := idna.New(idna.MapForLookup(), idna.BidiRule(), idna.RemoveLeadingDots(true), idna.VerifyDNSLength(true))
	ways := []func(string) (string, error){
		idna.Lookup.ToASCII,
		idna.Lookup.ToUnicode,
		idna.Registration.ToASCII,
		any.ToASCII,
		old.ToASCII,
		dots.ToASCII,
		idna.Punycode.ToASCII,
		idna.Punycode.ToUnicode,
	}
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()
	for _, name := range strings.Split(string(data), "\n") {
		if name == "" {
			continue
		}
		var cells []string
		for _, way := range ways {
			text, err := way(name)
			if err != nil {
				text = "!"
			}
			cells = append(cells, text)
		}
		fmt.Fprintln(out, strings.Join(cells, "\t"))
	}
}
