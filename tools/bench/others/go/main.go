// usage: bench PAGE [WARM_UP_PAGE]     (what it prints: ../../main.blood)
package main

import (
	"bytes"
	"fmt"
	"os"
	"time"

	"github.com/PuerkitoBio/goquery"
	"golang.org/x/net/html"
)

type answer struct {
	count int
	texts []string
}

type step struct {
	name string
	run  func(*goquery.Document) answer
}

var steps = []step{
	{"find_all", func(d *goquery.Document) answer { return answer{count: d.Find("a").Length()} }},
	{"select", func(d *goquery.Document) answer {
		return answer{count: d.Find("div p > a[href]:not(.external)").Length()}
	}},
	{"links", func(d *goquery.Document) answer {
		var texts []string
		d.Find("a[href]").Each(func(_ int, a *goquery.Selection) {
			texts = append(texts, a.AttrOr("href", ""), a.Text())
		})
		return answer{texts: texts}
	}},
	{"text", func(d *goquery.Document) answer { return answer{texts: []string{d.Text()}} }},
	{"print", func(d *goquery.Document) answer {
		var out bytes.Buffer
		must(html.Render(&out, d.Nodes[0]))
		return answer{texts: []string{out.String()}}
	}},
}

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func parse(page []byte) *goquery.Document {
	d, err := goquery.NewDocumentFromReader(bytes.NewReader(page))
	must(err)
	return d
}

func nodes(n *html.Node) int {
	total := 0
	for range n.Descendants() {
		total++
	}
	return total
}

// Runs job until it has taken half a second, or 25 times.
func repeat(before func(), job func()) []int64 {
	var times []int64
	for spent := int64(0); len(times) == 0 || spent < 5e8 && len(times) < 25; {
		before()
		start := time.Now()
		job()
		took := time.Since(start).Nanoseconds()
		times = append(times, took)
		spent += took
	}
	return times
}

func show(name string, answer int, times []int64) {
	fmt.Print(name, " ", answer)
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
	for begun := time.Now(); time.Since(begun) < 2*time.Second; {
		d := parse(small)
		for _, s := range steps {
			s.run(d)
		}
	}
	var d *goquery.Document
	times := repeat(func() { d = nil }, func() { d = parse(page) })
	show("parse", nodes(d.Nodes[0]), times)
	for _, s := range steps {
		var got answer
		times := repeat(func() { got = answer{} }, func() { got = s.run(d) })
		size := got.count
		for _, text := range got.texts {
			size += len(text)
		}
		show(s.name, size, times)
	}
}
