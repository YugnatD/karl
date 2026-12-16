-- Modeles de simulation : IOBUF, STARTUPE2 (CCLK rendu visible) et flash quad 0xEB.
library ieee; use ieee.std_logic_1164.all;
package prims_pkg is signal cclk : std_logic := '0'; end package;
library ieee; use ieee.std_logic_1164.all;
entity IOBUF is port (I, T : in std_logic; O : out std_logic; IO : inout std_logic); end entity;
architecture sim of IOBUF is begin IO <= I when T = '0' else 'Z'; O <= to_x01(IO); end architecture;
library ieee; use ieee.std_logic_1164.all; use work.prims_pkg.all;
entity STARTUPE2 is generic (PROG_USR : string := "FALSE"; SIM_CCLK_FREQ : real := 0.0);
  port (CFGCLK, CFGMCLK, EOS, PREQ : out std_logic; CLK, GSR, GTS, KEYCLEARB, PACK, USRCCLKO, USRCCLKTS, USRDONEO, USRDONETS : in std_logic); end entity;
architecture sim of STARTUPE2 is begin cclk <= transport USRCCLKO after 5 ns; end architecture;
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use work.prims_pkg.all;
entity flash_model is
  generic (FILENAME : string; SIZE : positive := 65536; TCLQV : time := 7 ns);
  port (cs_n : in std_logic; dq : inout std_logic_vector(3 downto 0)); end entity;
architecture sim of flash_model is
  type mem_t is array (natural range <>) of std_logic_vector(7 downto 0);
  type f_t is file of character;
  impure function load return mem_t is
    file f : f_t open read_mode is FILENAME; variable c : character; variable m : mem_t(0 to SIZE - 1) := (others => x"FF"); variable i : natural := 0;
  begin
    while not endfile(f) and i < SIZE loop read(f, c); m(i) := std_logic_vector(to_unsigned(character'pos(c), 8)); i := i + 1; end loop; return m;
  end function;
  signal m : mem_t(0 to SIZE - 1) := load;
begin
  process (cs_n, cclk)
    variable n : natural := 0; variable c : std_logic_vector(7 downto 0); variable a : std_logic_vector(23 downto 0); variable b, p : natural;
  begin
    if cs_n /= '0' then n := 0; dq <= "ZZZZ";
    else
      if rising_edge(cclk) then
        if n < 8 then c := c(6 downto 0) & dq(0); elsif n < 14 then a := a(19 downto 0) & dq; end if;
        if n = 7 then assert c = x"EB" report "commande inattendue" severity failure; end if;
        n := n + 1;
      end if;
      if falling_edge(cclk) and n >= 20 then
        b := n - 20; p := (to_integer(unsigned(a)) + b / 2) mod SIZE;
        if b mod 2 = 0 then dq <= "XXXX", m(p)(7 downto 4) after TCLQV; else dq <= "XXXX", m(p)(3 downto 0) after TCLQV; end if;
      end if;
    end if;
  end process;
end architecture;
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity DSP48E1 is
    generic (ACASCREG, ADREG, ALUMODEREG, AREG, BCASCREG, BREG, CARRYINREG, CARRYINSELREG, CREG, DREG, INMODEREG, MREG, OPMODEREG, PREG : integer;
             A_INPUT, B_INPUT, USE_DPORT, USE_MULT, USE_PATTERN_DETECT, USE_SIMD, AUTORESET_PATDET, SEL_MASK, SEL_PATTERN : string);
    port (ACOUT : out std_logic_vector(29 downto 0); BCOUT : out std_logic_vector(17 downto 0);
          CARRYCASCOUT : out std_logic; CARRYOUT : out std_logic_vector(3 downto 0);
          MULTSIGNOUT, OVERFLOW, PATTERNBDETECT, PATTERNDETECT, UNDERFLOW : out std_logic;
          P, PCOUT : out std_logic_vector(47 downto 0);
          A, ACIN : in std_logic_vector(29 downto 0); ALUMODE : in std_logic_vector(3 downto 0);
          B, BCIN : in std_logic_vector(17 downto 0); C, PCIN : in std_logic_vector(47 downto 0);
          CARRYCASCIN, CARRYIN : in std_logic; CARRYINSEL : in std_logic_vector(2 downto 0);
          CEA1, CEA2, CEAD, CEALUMODE, CEB1, CEB2, CEC, CECARRYIN, CECTRL, CED, CEINMODE, CEM, CEP, CLK : in std_logic;
          D : in std_logic_vector(24 downto 0); INMODE : in std_logic_vector(4 downto 0);
          MULTSIGNIN : in std_logic; OPMODE : in std_logic_vector(6 downto 0);
          RSTA, RSTALLCARRYIN, RSTALUMODE, RSTB, RSTC, RSTCTRL, RSTD, RSTINMODE, RSTM, RSTP : in std_logic);
end entity;
architecture sim of DSP48E1 is   -- AREG=BREG=MREG=PREG=OPMODEREG=1, ALUMODE=0, X,Y = M
  signal ar : signed(24 downto 0) := (others => '0'); signal br : signed(17 downto 0) := (others => '0');
  signal m : signed(42 downto 0) := (others => '0'); signal pr : signed(47 downto 0) := (others => '0'); signal o : std_logic_vector(6 downto 0) := (others => '0');
begin
  P <= std_logic_vector(pr);
  process (CLK) begin if rising_edge(CLK) then
    ar <= signed(A(24 downto 0)); br <= signed(B); m <= ar * br; o <= OPMODE;
    if CEP = '1' then
      if o = "0000101" then pr <= resize(m, 48); elsif o = "0100101" then pr <= pr + m; else pr <= (others => 'X'); end if;
    end if; end if; end process;
end architecture;
