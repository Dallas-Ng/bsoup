// usage: bench PAGE [WARM_UP_PAGE TAG]     (what it prints: ../../xml.blood)
package main

import (
	"fmt"
	"os"
	"strings"
	"time"

	"github.com/beevik/etree"
)

type answer struct {
	count int
	texts []string
}

type step struct {
	name string
	run  func(*etree.Document, string) answer
}

func text(e *etree.Element, out *strings.Builder) {
	for _, c := range e.Child {
		switch c := c.(type) {
		case *etree.CharData:
			out.WriteString(c.Data)
		case *etree.Element:
			text(c, out)
		}
	}
}

var steps = []step{
	{"find_all", func(d *etree.Document, tag string) answer { return answer{count: len(d.FindElements("//" + tag))} }},
	{"items", func(d *etree.Document, _ string) answer {
		var texts []string
		for _, item := range d.FindElements("//item") {
			for _, name := range []string{"title", "link", "pubDate", "dc:creator"} {
				t := ""
				if c := item.SelectElement(name); c != nil {
					t = c.Text()
				}
				texts = append(texts, t)
			}
		}
		return answer{texts: texts}
	}},
	{"text", func(d *etree.Document, _ string) answer {
		var out strings.Builder
		text(&d.Element, &out)
		return answer{texts: []string{out.String()}}
	}},
	{"print", func(d *etree.Document, _ string) answer {
		out, err := d.WriteToString()
		must(err)
		return answer{texts: []string{out}}
	}},
}

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func parse(page []byte) *etree.Document {
	d := etree.NewDocument()
	must(d.ReadFromBytes(page))
	return d
}

func nodes(e *etree.Element) int {
	n := len(e.Child)
	for _, c := range e.ChildElements() {
		n += nodes(c)
	}
	return n
}

// repeat runs job until it has taken half a second, or 25 times.
func repeat[T any](job func() T) (T, []int64) {
	var kept, none T
	var times []int64
	for spent := int64(0); len(times) == 0 || spent < 500_000_000 && len(times) < 25; {
		kept = none
		start := time.Now()
		kept = job()
		took := time.Since(start).Nanoseconds()
		times = append(times, took)
		spent += took
	}
	return kept, times
}

func show(name string, size int, times []int64) {
	fmt.Print(name, " ", size)
	for _, t := range times {
		fmt.Print(" ", t)
	}
	fmt.Println()
}

func main() {
	page, err := os.ReadFile(os.Args[1])
	must(err)
	if len(os.Args) == 2 {
		parse(page)
		return
	}
	small, err := os.ReadFile(os.Args[2])
	must(err)
	tag := os.Args[3]
	for begun := time.Now(); time.Since(begun) < 2*time.Second; {
		d := parse(small)
		for _, s := range steps {
			s.run(d, tag)
		}
	}
	d, times := repeat(func() *etree.Document { return parse(page) })
	show("parse", nodes(&d.Element), times)
	for _, s := range steps {
		a, times := repeat(func() answer { return s.run(d, tag) })
		size := a.count
		for _, t := range a.texts {
			size += len(t)
		}
		show(s.name, size, times)
	}
}
