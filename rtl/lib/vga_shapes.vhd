-- VGA 640x480@60 (pixel 25 MHz) : une forme calculee a la volee, sans memoire d'image.
-- Chaque etape (numero en commentaire) dure un pixel ; les carres sont faits en deux etapes (timing).
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity vga_shapes is
  port (clk : in std_logic; show : in std_logic; shape : in unsigned(2 downto 0); color : in std_logic_vector(2 downto 0);
        r, g, b : out std_logic_vector(3 downto 0); hs, vs : out std_logic);
end entity;
architecture rtl of vga_shapes is
  signal div : unsigned(1 downto 0) := "00"; signal pe : std_logic := '0';
  signal hc, vc : unsigned(9 downto 0) := (others => '0');
  signal x, y, hy : signed(10 downto 0) := (others => '0');
  signal ax, ay, hxa, hya : unsigned(9 downto 0) := (others => '0');
  subtype p_t is signed(21 downto 0);
  signal x243, y79, x150, y207, y256, y256d, x444 : p_t := (others => '0');
  type pp_t is record hh, hl, ll : unsigned(9 downto 0); end record;
  constant PP0 : pp_t := (others => (others => '0'));
  signal px, py, qx, qy : pp_t := PP0; signal xx, yy, hxx, hyy : unsigned(20 downto 0) := (others => '0');
  signal pent : std_logic_vector(4 downto 0) := (others => '0'); signal dsum : unsigned(10 downto 0) := (others => '0');
  signal star, sq, dia, bas : std_logic_vector(6 downto 0) := (others => '0'); signal circ, circ6, disc, side, side5, side6, pix : std_logic := '0';
  signal hp, vp, de : std_logic_vector(7 downto 0) := (others => '0');
begin
  process (clk)
    variable n : natural range 0 to 5;
    function k(a : signed; c : integer) return signed is begin return resize(a * to_signed(c, 10), 22); end function;
    function bt(c : boolean) return std_logic is begin if c then return '1'; else return '0'; end if; end function;
    function pp(a : unsigned(9 downto 0)) return pp_t is begin return (a(9 downto 5) * a(9 downto 5), a(9 downto 5) * a(4 downto 0), a(4 downto 0) * a(4 downto 0)); end function;
    function sqr(p : pp_t) return unsigned is begin return ('0' & p.hh & p.ll) + resize(p.hl & "000000", 21); end function;
  begin if rising_edge(clk) then
    div <= div + 1; pe <= '0'; if div = 3 then pe <= '1'; end if;
    if pe = '1' then
      if hc = 799 then hc <= (others => '0'); if vc = 524 then vc <= (others => '0'); else vc <= vc + 1; end if; else hc <= hc + 1; end if;
      hp <= hp(6 downto 0) & bt(not (hc >= 656 and hc < 752)); vp <= vp(6 downto 0) & bt(not (vc >= 490 and vc < 492)); de <= de(6 downto 0) & bt(hc < 640 and vc < 480);
      -- 1
      x <= signed('0' & hc) - 320; y <= signed('0' & vc) - 250;
      -- 2
      ax <= unsigned(resize(abs(x), 10)); ay <= unsigned(resize(abs(y), 10)); hy <= y + 65;
      y79 <= k(y, 79); x243 <= k(x, 243); x150 <= k(x, 150); y207 <= k(y, 207); y256 <= resize(y & x"00", 22);
      bas <= bas(5 downto 0) & bt(y <= 111);
      -- 3 : etoile = au moins 4 des 5 demi-plans du pentagramme (R = 200)
      pent <= bt(-y256 <= 15821) & bt(x243 - y79 <= 15821) & bt(-x243 - y79 <= 15821) & bt(y207 - x150 <= 15821) & bt(x150 + y207 <= 15821);
      px <= pp(ax); py <= pp(ay); sq <= sq(5 downto 0) & bt(ax <= 140 and ay <= 140);
      if ax >= 75 then hxa <= ax - 75; else hxa <= 75 - ax; end if; hya <= unsigned(resize(abs(hy), 10));
      dsum <= resize(ax, 11) + unsigned(resize(abs(resize(hy, 12) - 75), 11));
      x444 <= signed(resize(ax * to_unsigned(444, 9), 22)); y256d <= y256;
      -- 4
      n := 0; for i in pent'range loop if pent(i) = '1' then n := n + 1; end if; end loop;
      star <= star(5 downto 0) & bt(n >= 4);
      xx <= sqr(px); yy <= sqr(py); qx <= pp(hxa); qy <= pp(hya); dia <= dia(5 downto 0) & bt(dsum <= 150); side <= bt(x444 - y256d <= 46080);
      -- 5
      circ <= bt(xx + yy <= 28900); hxx <= sqr(qx); hyy <= sqr(qy); side5 <= side;
      -- 6 : disques du coeur, poses sur les cotes hauts du losange
      disc <= bt(hxx + hyy <= 11250); circ6 <= circ; side6 <= side5;
      -- 7
      case to_integer(shape) is
        when 0 => pix <= star(2); when 1 => pix <= circ6; when 2 => pix <= sq(3);
        when 3 => pix <= side6 and bas(4); when others => pix <= dia(2) or disc;
      end case;
      -- 8
      hs <= hp(6); vs <= vp(6); r <= x"0"; g <= x"0"; b <= x"0";
      if de(6) = '1' and pix = '1' and show = '1' then r <= (others => color(2)); g <= (others => color(1)); b <= (others => color(0)); end if;
    end if;
  end if; end process;
end architecture;
