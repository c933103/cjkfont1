# Run inside a clean enc2xs build with perl -Mblib /path/to/check_cccii.pl
use strict;
use warnings;
use Encode qw(encode decode FB_CROAK LEAVE_SRC);
use Encode::CCCIIProbe;
use Unicode::Normalize qw(NFC NFKC);
my $flags = FB_CROAK | LEAVE_SRC;
open my $table, '<', 'cccii.ucm' or die $!;
my %count;
my $n = 0;
while (<$table>) {
    next unless /^<U([A-F0-9]+)> ((?:\\x[0-9A-F]{2}){3}) \|0/i;
    my ($cp, $hex) = (hex $1, $2);
    $hex =~ s/\\x//g;
    my $bytes = pack 'H*', $hex;
    my $text = decode('cccii', $bytes, $flags);
    die "decode $hex" unless $text eq chr $cp;
    my $encoded = encode('cccii', chr($cp), $flags);
    die "inverse $hex" unless decode('cccii', $encoded, $flags) eq chr $cp;
    ++$n;
    for my $form (qw(raw NFC NFKC)) {
        my $value = $form eq 'raw' ? $text : $form eq 'NFC' ? NFC($text) : NFKC($text);
        my $back = eval { encode('cccii', $value, $flags) };
        my $result = !defined($back) ? 'unencodable' : $bytes eq $back ? 'exact' : 'changed';
        ++$count{$form}{$result};
    }
}
die "incomplete input" unless $n == 46089;
print "form\texact\tchanged\tunencodable\n";
for my $form (qw(raw NFC NFKC)) {
    print join("\t", $form, map { $count{$form}{$_} // 0 } qw(exact changed unencodable)), "\n";
}
die "raw round trip failed" unless $count{raw}{exact} == $n;
