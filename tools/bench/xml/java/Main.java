// usage: java -cp jsoup.jar:. Main LIBRARY PAGE [WARM_UP_PAGE TAG]     (what it prints: ../../xml.blood)
import java.io.StringReader;
import java.io.StringWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.function.Supplier;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.transform.TransformerFactory;
import javax.xml.transform.dom.DOMSource;
import javax.xml.transform.stream.StreamResult;
import org.jsoup.Jsoup;
import org.jsoup.parser.Parser;
import org.w3c.dom.Document;
import org.w3c.dom.Element;
import org.w3c.dom.Node;
import org.xml.sax.InputSource;

public class Main {
    record Answer(long count, List<String> texts) {}
    record Timed<T>(T answer, List<Long> times) {}
    /** How to parse, how to count nodes, and the steps. */
    record Library<D>(Function<String, D> parse, Function<D, Long> nodes, Map<String, Function<D, Answer>> steps) {}

    static final String[] NAMES = {"title", "link", "pubDate", "dc:creator"};
    static Object kept;

    static Answer texts(String text) { return new Answer(0, List.of(text)); }

    static Library<org.jsoup.nodes.Document> jsoup(String tag) {
        var steps = new LinkedHashMap<String, Function<org.jsoup.nodes.Document, Answer>>();
        steps.put("find_all", d -> new Answer(d.getElementsByTag(tag).size(), List.of()));
        steps.put("items", d -> {
            var out = new ArrayList<String>();
            for (var item : d.getElementsByTag("item")) {
                for (String name : NAMES) {
                    var found = item.getElementsByTag(name).first();
                    out.add(found == null ? "" : found.wholeText());
                }
            }
            return new Answer(0, out);
        });
        steps.put("text", d -> texts(d.wholeText()));
        steps.put("print", d -> texts(d.outerHtml()));
        return new Library<>(page -> {
            var d = Jsoup.parse(page, "", Parser.xmlParser());
            d.outputSettings().prettyPrint(false);
            return d;
        }, d -> d.nodeStream().count() - 1, steps);
    }

    static long nodes(Node n) {
        long count = 0;
        for (Node c = n.getFirstChild(); c != null; c = c.getNextSibling()) count += 1 + nodes(c);
        return count;
    }

    static Library<Document> jdk(String tag) {
        var steps = new LinkedHashMap<String, Function<Document, Answer>>();
        steps.put("find_all", d -> new Answer(d.getElementsByTagName(tag).getLength(), List.of()));
        steps.put("items", d -> {
            var out = new ArrayList<String>();
            var items = d.getElementsByTagName("item");
            for (int i = 0; items.item(i) instanceof Element item; i++) {
                for (String name : NAMES) {
                    var found = item.getElementsByTagName(name).item(0);
                    out.add(found == null ? "" : found.getTextContent());
                }
            }
            return new Answer(0, out);
        });
        steps.put("text", d -> texts(d.getDocumentElement().getTextContent()));
        steps.put("print", d -> {
            try {
                var out = new StringWriter();
                TransformerFactory.newInstance().newTransformer().transform(new DOMSource(d), new StreamResult(out));
                return texts(out.toString());
            } catch (Exception e) { throw new RuntimeException(e); }
        });
        return new Library<>(page -> {
            try {
                var factory = DocumentBuilderFactory.newInstance();
                factory.setNamespaceAware(true);
                factory.setFeature("http://apache.org/xml/features/nonvalidating/load-external-dtd", false);
                return factory.newDocumentBuilder().parse(new InputSource(new StringReader(page)));
            } catch (Exception e) { throw new RuntimeException(e); }
        }, Main::nodes, steps);
    }

    /** Runs `job` until it has taken half a second, or 25 times. */
    static <T> Timed<T> repeat(Supplier<T> job) {
        var times = new ArrayList<Long>();
        T answer = null;
        for (long spent = 0; times.isEmpty() || spent < 500_000_000L && times.size() < 25;) {
            answer = null;
            long start = System.nanoTime();
            answer = job.get();
            long took = System.nanoTime() - start;
            times.add(took);
            spent += took;
        }
        return new Timed<>(answer, times);
    }

    static void show(String name, long answer, List<Long> times) {
        var out = new StringBuilder(name + " " + answer);
        for (long t : times) out.append(" ").append(t);
        System.out.println(out);
    }

    static <D> void run(Library<D> library, String[] args) throws Exception {
        String page = Files.readString(Path.of(args[1]));
        if (args.length == 2) {
            kept = library.parse().apply(page);
            return;
        }
        String small = Files.readString(Path.of(args[2]));
        for (long begun = System.nanoTime(); System.nanoTime() - begun < 2_000_000_000L;) {
            D d = library.parse().apply(small);
            for (var step : library.steps().values()) kept = step.apply(d);
        }
        var parsed = repeat(() -> library.parse().apply(page));
        D d = parsed.answer();
        show("parse", library.nodes().apply(d), parsed.times());
        library.steps().forEach((name, step) -> {
            var done = repeat(() -> step.apply(d));
            long size = done.answer().count();
            for (String text : done.answer().texts()) size += text.getBytes(StandardCharsets.UTF_8).length;
            show(name, size, done.times());
        });
    }

    public static void main(String[] args) throws Exception {
        String tag = args.length > 3 ? args[3] : "";
        if (args[0].equals("jsoup")) run(jsoup(tag), args); else run(jdk(tag), args);
    }
}
