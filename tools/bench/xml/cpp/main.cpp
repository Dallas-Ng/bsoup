// usage: bench LIBRARY PAGE [WARM_UP_PAGE TAG]     (what it prints: ../../xml.blood)
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <functional>
#include <iterator>
#include <string>
#include <vector>
#include "pugixml.hpp"
#include "rapidxml.hpp"
// Its printing needs these named before it is read.
namespace rapidxml { namespace internal {
template <class O, class C> O print_children(O, const xml_node<C>*, int, int);
template <class O, class C> O print_attributes(O, const xml_node<C>*, int);
template <class O, class C> O print_data_node(O, const xml_node<C>*, int, int);
template <class O, class C> O print_cdata_node(O, const xml_node<C>*, int, int);
template <class O, class C> O print_element_node(O, const xml_node<C>*, int, int);
template <class O, class C> O print_declaration_node(O, const xml_node<C>*, int, int);
template <class O, class C> O print_comment_node(O, const xml_node<C>*, int, int);
template <class O, class C> O print_doctype_node(O, const xml_node<C>*, int, int);
template <class O, class C> O print_pi_node(O, const xml_node<C>*, int, int);
}}
#include "rapidxml_print.hpp"

using Clock = std::chrono::steady_clock;
using Texts = std::vector<std::string>;
struct Answer { size_t count = 0; Texts texts; };

static size_t size_of(const Answer& a) {
    size_t n = a.count;
    for (auto& t : a.texts) n += t.size();
    return n;
}

/// Runs `job` until it has taken half a second, or 25 times. `clean` isn't timed.
template <class Job, class Clean> static void repeat(std::vector<long long>& times, Job job, Clean clean) {
    long long spent = 0;
    while (times.empty() || (spent < 500000000 && times.size() < 25)) {
        clean();
        auto start = Clock::now();
        job();
        long long took = std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - start).count();
        times.push_back(took);
        spent += took;
    }
}

static void show(const char* name, size_t answer, const std::vector<long long>& times) {
    printf("%s %zu", name, answer);
    for (long long t : times) printf(" %lld", t);
    printf("\n");
}

struct Pugi {
    pugi::xml_document d;
    void clear() { d.reset(); }
    // Everything that the others keep: comments, instructions and the space between tags.
    void parse(const std::string& page) {
        if (!d.load_buffer(page.data(), page.size(), pugi::parse_full | pugi::parse_ws_pcdata)) exit(1);
    }
    template <class F> void walk(pugi::xml_node top, F f) const {
        pugi::xml_node n = top.first_child();
        while (n) {
            f(n);
            if (n.first_child()) { n = n.first_child(); continue; }
            while (n != top && !n.next_sibling()) n = n.parent();
            if (n == top) break;
            n = n.next_sibling();
        }
    }
    size_t nodes() const { size_t k = 0; walk(d, [&](pugi::xml_node) { k++; }); return k; }
    Answer find_all(const char* tag) const {
        std::vector<pugi::xml_node> found;
        walk(d, [&](pugi::xml_node n) { if (!strcmp(n.name(), tag)) found.push_back(n); });
        return {found.size(), {}};
    }
    Answer items() const {
        Answer a;
        walk(d, [&](pugi::xml_node n) {
            if (strcmp(n.name(), "item")) return;
            for (const char* name : {"title", "link", "pubDate", "dc:creator"}) a.texts.push_back(n.child_value(name));
        });
        return a;
    }
    Answer text() const {
        std::string out;
        walk(d, [&](pugi::xml_node n) { if (n.type() == pugi::node_pcdata || n.type() == pugi::node_cdata) out += n.value(); });
        return {0, {out}};
    }
    Answer print() const {
        struct Out : pugi::xml_writer { std::string s; void write(const void* p, size_t n) override { s.append((const char*)p, n); } } out;
        d.save(out, "", pugi::format_raw);
        return {0, {std::move(out.s)}};
    }
};

struct Rapid {
    using Node = rapidxml::xml_node<>;
    std::vector<char> text_;
    rapidxml::xml_document<> d;
    void clear() { d.clear(); std::vector<char>().swap(text_); }
    void parse(const std::string& page) {
        // It writes into the text it is given.
        text_.assign(page.begin(), page.end());
        text_.push_back(0);
        d.parse<rapidxml::parse_validate_closing_tags | rapidxml::parse_comment_nodes | rapidxml::parse_pi_nodes>(text_.data());
    }
    template <class F> void walk(F f) const {
        const Node* n = d.first_node();
        while (n) {
            f(n);
            if (n->first_node()) { n = n->first_node(); continue; }
            while (n && !(n->parent() && n->next_sibling())) n = n->parent();
            if (n) n = n->next_sibling();
        }
    }
    size_t nodes() const { size_t k = 0; walk([&](const Node*) { k++; }); return k; }
    static bool named(const Node* n, const char* name, size_t len) { return n->name_size() == len && !memcmp(n->name(), name, len); }
    Answer find_all(const char* tag) const {
        std::vector<const Node*> found;
        size_t len = strlen(tag);
        walk([&](const Node* n) { if (named(n, tag, len)) found.push_back(n); });
        return {found.size(), {}};
    }
    Answer items() const {
        Answer a;
        walk([&](const Node* n) {
            if (!named(n, "item", 4)) return;
            for (const char* name : {"title", "link", "pubDate", "dc:creator"}) {
                const Node* c = n->first_node(name);
                const Node* t = c ? c->first_node() : nullptr;
                a.texts.push_back(t ? std::string(t->value(), t->value_size()) : "");
            }
        });
        return a;
    }
    Answer text() const {
        std::string out;
        walk([&](const Node* n) { if (n->type() == rapidxml::node_data || n->type() == rapidxml::node_cdata) out.append(n->value(), n->value_size()); });
        return {0, {out}};
    }
    Answer print() const {
        std::string out;
        rapidxml::print(std::back_inserter(out), d, rapidxml::print_no_indenting);
        return {0, {std::move(out)}};
    }
};

static std::string read(const char* path) {
    std::ifstream f(path, std::ios::binary);
    return {std::istreambuf_iterator<char>(f), {}};
}

template <class Library> static int run(int argc, char** argv) {
    std::string page = read(argv[2]);
    static Library d;
    if (argc == 3) { d.parse(page); return 0; }
    std::string small = read(argv[3]);
    const char* tag = argv[4];
    std::vector<std::pair<const char*, std::function<Answer()>>> steps = {
        {"find_all", [&] { return d.find_all(tag); }}, {"items", [] { return d.items(); }},
        {"text", [] { return d.text(); }}, {"print", [] { return d.print(); }}};
    size_t kept = 0;
    for (auto begun = Clock::now(); Clock::now() - begun < std::chrono::seconds(2);) {
        d.clear();
        d.parse(small);
        for (auto& s : steps) kept += size_of(s.second());
    }
    std::vector<long long> times;
    repeat(times, [&] { d.parse(page); }, [] { d.clear(); });
    show("parse", d.nodes(), times);
    for (auto& s : steps) {
        Answer a;
        times.clear();
        repeat(times, [&] { a = s.second(); }, [&] { a = Answer(); });
        show(s.first, size_of(a), times);
    }
    return kept == 1;
}

int main(int argc, char** argv) { return !strcmp(argv[1], "pugixml") ? run<Pugi>(argc, argv) : run<Rapid>(argc, argv); }
